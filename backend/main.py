#Import libraries
import os
from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pymongo import MongoClient
from dotenv import load_dotenv
from backend.rate_limiter import check_rate_limit
import json
from langchain_google_genai import ChatGoogleGenerativeAI
from backend.validator import validate_pipeline
from pydantic import BaseModel, Field
from bson import json_util
from backend.answer_cache import (
    get_cached_answer,
    record_question,
    save_cached_answer,
    view_cache
)

#since I am running the app from the main folder its backend.schema
from backend.schema import DATABASE_SCHEMA, QUERY_RULES
MODEL_NAME="gemini-3.5-flash-lite"
MAX_RESULTS = 100

#System prompt
SYSTEM_PROMPT = f"""
You are an AI assistant specializing in California State procurement data.

Your task is to convert natural-language questions into MongoDB aggregation pipelines.

DATABASE INFORMATION:
{DATABASE_SCHEMA}

QUERY RULES:
{QUERY_RULES}

IMPORTANT:
- Generate accurate MongoDB aggregation pipelines.
- Use only the available database fields.
- Never invent data or field names.
- Do not execute queries yourself.
"""

# Load environment variables
load_dotenv()

# Connect to MongoDB
client = MongoClient(os.getenv("MONGO_URI"))

db = client[os.getenv("DATABASE_NAME")]
collection = db[os.getenv("COLLECTION_NAME")]

#choosing the LLM model
llm = ChatGoogleGenerativeAI(
    model=MODEL_NAME,
    api_key=os.getenv("GEMINI_API_KEY")
)

# Create FastAPI application
app = FastAPI(title="Procurement AI API")
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request, exc):
    for error in exc.errors():
        if error["type"] == "string_too_long":
            return JSONResponse(
                status_code=422,
                content={
                    "detail": "Your question is too long. Please keep it under 1,000 characters."
                }
            )

    return JSONResponse(
        status_code=422,
        content={"detail": "Invalid request. Please check your input."}
    )
#Setting the access points
@app.get("/")
def home():
    return {"message": "Procurement AI Backend is running!"}

@app.get("/test-gemini")
def test_gemini():
    response = llm.invoke("Explain what a procurement is in two sentences.")

    return {
        "model": MODEL_NAME,
        "response": response.content
    }

@app.get("/health")
def health():
    try:
        client.admin.command("ping")

        return {
            "status": "connected",
            "database": db.name,
            "collection": collection.name,
            "documents": collection.count_documents({})
        }

    except Exception as e:
        return {"status": "error", "message": str(e)}




# Define the structure of incoming questions
class QuestionRequest(BaseModel):
    question: str = Field(
        min_length=1,
        max_length=1000,
        strip_whitespace=True
    )

    conversation_history: list[dict[str, str]] = Field(
        default_factory=list
    )


# Create a POST endpoint
import time

@app.post("/ask")
def ask_question(request: QuestionRequest, http_request: Request):

    start = time.time()
    user_id = http_request.client.host

    if not check_rate_limit(user_id):
        raise HTTPException(
        status_code=429,
        detail="Too many requests. Please try again later."
        )
    
    try:
        classification = classify_question(
        request.question,
        request.conversation_history
        )
    except Exception as e:
        if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
            raise HTTPException(
            status_code=429,
            detail="Gemini API quota exceeded. Please try again later."
            )

        raise HTTPException(
            status_code=502,
            detail="Failed to classify your question."
        )
    interpreted_question = classification.get("interpreted_question", "")

    # Check cache only for data queries
    if classification["category"] == "data_query":
        cache_key = interpreted_question.strip().lower()
        cached_response = get_cached_answer(cache_key)

        if cached_response is not None:
            #print("from_Cache")
            #view_cache()
            return cached_response
    response = handle_conversation(classification)

    if response:
        return {
        "question": request.question,
        "answer": response,
        "generated_pipeline": [],
        "result": [],
        "timing": {}
        }

    # Generate pipeline using Gemini
    try:
        interpreted_question = classification["interpreted_question"]
        pipeline_text = generate_pipeline(interpreted_question)
    except Exception as e:
        if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
            raise HTTPException(
            status_code=429,
            detail="Gemini API quota exceeded. Please try again later."
            )

        raise HTTPException(
        status_code=502,
        detail="Failed to generate the MongoDB pipeline."
        )
    gemini_time = time.time() - start

    # Convert JSON string into Python format
    try:
        pipeline = json_util.loads(pipeline_text)
    except Exception:
        raise HTTPException(
        status_code=400,
        detail="Gemini returned an invalid MongoDB pipeline."
    )

    # Validate pipeline
    try:
        validate_pipeline(pipeline)
    except ValueError as e:
        raise HTTPException(
        status_code=400,
        detail=str(e)
    )

    #limit 100 documents only
    pipeline.append({"$limit": MAX_RESULTS})

    # Execute pipeline in MongoDB
    db_start = time.time()
    try:
        result = list(collection.aggregate(pipeline, maxTimeMS=10000))

    except Exception as e:
        print("\n========== MONGODB ERROR ==========")
        print(repr(e))
        print("===================================\n")

        
        raise HTTPException(
            status_code=400,
            detail={
                "message": "MongoDB could not execute the generated pipeline.",
                "mongodb_error": repr(e),
                "gemini_raw_output": pipeline_text,
                "generated_pipeline": json_util.dumps(
                    pipeline, indent=2
                )
             }
        )

    result = result[:MAX_RESULTS]
    mongodb_time = time.time() - db_start
    answer_start = time.time()

    try:
        answer = generate_answer(request.question, result)
    except Exception:
        answer = "The query was successful, but I couldn't generate a natural-language answer."

    answer_time = time.time() - answer_start

    response_data = {
        "question": request.question,
        "interpreted_question": classification.get("interpreted_question", ""),
        "answer": answer,
        "generated_pipeline": pipeline,
        "result": result,
        "timing": {
            "pipeline_generation_seconds": round(gemini_time, 2),
            "mongodb_seconds": round(mongodb_time, 2),
            "answer_generation_seconds": round(answer_time, 2)
        }
    }

# Cache only complete data queries
    if classification["category"] == "data_query" and interpreted_question.strip():

        cache_key = interpreted_question.strip().lower()

        cached_response = get_cached_answer(cache_key)

        if cached_response is not None:
            #print("from_Cache")
            #view_cache()
            return cached_response
    return response_data

def generate_pipeline(question, conversation_history=None):
    prompt = f"""
    {SYSTEM_PROMPT}

    User question: {question}

    Generate the MongoDB aggregation pipeline as a JSON array.
    Return only the JSON array.
    """

    response = llm.invoke(prompt)

    content = response.content

    if isinstance(content, list):
        answer = "\n".join(
            part.get("text", "")
            for part in content
            if isinstance(part, dict) and part.get("type") == "text"
        )
    else:
        answer = str(content)

    return answer

    #return '[{"$match": {"$where": "this.Total Price > 100"}}]'

def generate_answer(question, result):
    prompt = f"""
    You are a procurement data analyst.

    Answer the user's question using only the MongoDB results provided.
    Do not invent information.
    Explain the results clearly and concisely.

    User question:
    {question}

    MongoDB results:
    {result}

    Provide a natural-language answer.
    """

    response = llm.invoke(prompt)

    content = response.content

    if isinstance(content, list):
        answer = []
        for part in content:
            if isinstance(part, dict) and part.get("type") == "text":
                answer.append(part.get("text", ""))
        return "\n".join(answer).strip()

    return str(content).strip()



def classify_question(question, conversation_history=None):
    history_text = format_conversation_history(conversation_history)

    prompt = f"""
    You are the intent classifier and question interpreter for
    a California procurement data assistant.

    Your job is to understand the user's intent, use conversation
    history when relevant, and classify the complete request.

    DATABASE INFORMATION:
    {DATABASE_SCHEMA}

    QUERY RULES:
    {QUERY_RULES}

    CONVERSATION HISTORY:
    {history_text}

    LATEST USER MESSAGE:
    {question}


    TASK 1: INTERPRET THE USER'S MESSAGE

    Determine what the user is asking.

    - First, check whether the latest message is a new request
      or a continuation of the previous conversation.
    - Use conversation history only when it is relevant to
      understanding the latest message.
    - If the message is a follow-up, reconstruct the complete
      intended question using the previous context.
    - Preserve relevant details such as departments, suppliers,
      dates, metrics, filters, and comparisons.
    - Change only the details explicitly modified by the user.
    - If the user introduces a completely new topic, do not
      carry over unrelated details from previous messages.
    - If the latest message is already a complete question,
      preserve its original meaning.
    - Never invent missing information or assume details
      that cannot be established from the conversation.
    - If the intended request cannot be determined, ask
      the user for clarification.


    TASK 2: CLASSIFY THE COMPLETE REQUEST

    Choose exactly one category:

    1. conversation
       Greetings, thanks, and casual conversation.

    2. general_question
       General questions about procurement, the dataset,
       or the assistant that do not require database retrieval.

    3. data_query
       Questions requiring information, calculations,
       comparisons, or analysis using the MongoDB dataset.

    4. unsupported
       Requests outside the assistant's supported capabilities
       or questions about information unavailable in the dataset.

    5. clarification
       Requests that cannot be understood without additional
       information from the user.


    CLASSIFICATION RULES:

    - Classify the complete interpreted request, not just
      the latest message.
    - Follow DATABASE INFORMATION and QUERY RULES.
    - Do not classify unavailable data as data_query.
    - Do not generate or execute MongoDB queries or pipelines.
    - Do not invent database information.
    - For conversation, general_question, unsupported,
      and clarification, provide a natural and helpful response.
    - For data_query, leave response empty.


    TASK 3: RETURN THE RESULT

    Return ONLY valid JSON using exactly this structure:

    {{
        "category": "one category",
        "response": "your response",
        "interpreted_question": "complete intended question"
    }}

    OUTPUT RULES:

    - For data_query:
      - response must be an empty string.
      - interpreted_question must contain the complete
        intended question.

    - For conversation, general_question, and unsupported:
      - interpreted_question must be an empty string.

    - For clarification:
      - response must explain what information is missing.
      - interpreted_question must be an empty string.

    - Use the user's original language.
    - Do not include Markdown, code blocks, or explanations
      outside the JSON.
    """

    response = llm.invoke(prompt)
    content = response.content

    if isinstance(content, list):
        content = "\n".join(
            part.get("text", "")
            for part in content
            if isinstance(part, dict) and part.get("type") == "text"
        )

    try:
        classification = json.loads(content)
        category = classification.get("category")
        response = classification.get("response", "")
        interpreted_question = classification.get("interpreted_question", "")
    except json.JSONDecodeError:
        return {
            "category": "clarification",
            "response": "I'm sorry, I couldn't understand your request. Could you rephrase it?",
            "interpreted_question": ""
        }

    allowed_categories = [
        "conversation",
        "general_question",
        "data_query",
        "unsupported",
        "clarification"
    ]

    if category not in allowed_categories:
        return {
            "category": "clarification",
            "response": "Could you please clarify your question?",
            "interpreted_question": ""
        }

    if category == "data_query" and not interpreted_question.strip():
        return {
            "category": "clarification",
            "response": "Could you please clarify what information you want to retrieve?",
            "interpreted_question": ""
        }

    return {
    "category": category,
    "response": response,
    "interpreted_question": interpreted_question
    }

def handle_conversation(classification):
    if classification["category"] == "data_query":
        return None

    return classification["response"]

def format_conversation_history(conversation_history):
    if not conversation_history:
        return "No previous conversation."

    history_text = ""

    for message in conversation_history:
        role = message["role"]
        content = message["content"]

        history_text += f"{role}: {content}\n"

    return history_text
