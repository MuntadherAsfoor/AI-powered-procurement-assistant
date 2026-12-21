# ProcureAI – California Procurement Assistant

An AI-powered conversational assistant for analyzing California State procurement data from 2012–2015. ProcureAI allows users to ask natural-language questions about government purchases.

## Overview

ProcureAI uses Google's Gemini model (you can change that) to interpret natural-language questions and generate MongoDB aggregation pipelines. The pipelines are validated and executed against a MongoDB database containing California procurement records (there is a file called uploadToMongoDB.ipynb to upload your data to the database). The results are then summarized into readable answers.

The project was developed as an AI engineering assessment prototype.

## Features

- **Natural Language Queries:** Ask questions about procurement data using everyday language.
- **Question Classification:** Automatically identifies the type and intent of each question to determine how it should be handled by the assistant.
- **AI-Powered Query Generation:** Uses Google Gemini to convert questions into MongoDB aggregation pipelines.
- **Conversational Context:** Supports follow-up questions using conversation history.
- **Data Validation:** Validates generated MongoDB pipelines against allowed stages and operators.
- **Read-Only Database Access:** Designed for querying and analyzing data without modifying records.
- **Interactive Interface:** Chainlit-based chat interface.
- **Debug Mode:** Optional debugging information, including interpreted questions, generated pipelines, query results, and execution timings.
- **Rate Limiting:** Helps prevent excessive API requests.
- **Response Caching:** Supports caching repeated queries to reduce unnecessary processing.

## Technologies Used

| Technology | Purpose |
|---|---|
| Python 3.12 | Main programming language |
| FastAPI | Backend API |
| Chainlit | user interface |
| MongoDB Atlas | Procurement data storage |
| Google Gemini | Natural-language understanding and query generation |
| PyMongo | MongoDB connectivity and aggregation |
| LangChain Google GenAI | Gemini integration |
| Pydantic | Request validation |

## Architecture

The application follows a frontend-backend architecture.

```text
                 User
                  |
                  v
           Chainlit Frontend
                  |
                  v
             FastAPI API
                  |
                  v
          Google Gemini Model
                  |
                  v
       MongoDB Pipeline Validator
                  |
                  v
             MongoDB Atlas
                  |
                  v
           Query Results
                  |
                  v
          Gemini Answer Generation
                  |
                  v
          Chainlit Chat Response
```

## Project Structure

```text
procurement-ai/
│
├── backend/
│   ├── main.py              # FastAPI application and AI logic
│   ├── schema.py            # Database schema and query rules
│   ├── validator.py         # MongoDB pipeline validation
│   ├── rate_limiter.py      # API rate limiting
│   └── answer_cache.py      # Response caching
│
├── frontend/
│   └── app.py               # Chainlit chat interface
│
├── .env                     # Environment variables (not committed)
├── .gitignore
├── requirements.txt
└── README.md
```

## Dataset

The project uses the **State of California Purchase Order Data Extract (2012–2015)** dataset, available on Kaggle.

The dataset contains procurement purchase-order records from California state departments.

Database configuration:

- Database: `procurement_db`
- Collection: `california_purchase_orders`
- Records: 346,018 documents

The application uses `Creation Date` as the default date field for date-based queries. Purchase orders are distinguished using the combination of department name and purchase order number.

## Installation and Setup

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/procurement-ai.git
cd procurement-ai
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

Activate it:

**Windows:**

```bash
venv\Scripts\activate
```

**Linux/macOS:**

```bash
source venv/bin/activate
```

### 3. Install dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure environment variables

Create a `.env` file in the project root:

```env
GEMINI_API_KEY=your_gemini_api_key
MONGO_URI=your_mongodb_connection_string
DATABASE_NAME=procurement_db
COLLECTION_NAME=california_purchase_orders
```

Replace the placeholder values with your actual credentials and MongoDB connection string.

You will need:
- A Google Gemini API key.
- A MongoDB Atlas cluster.
- The procurement dataset imported into the specified database and collection.

### 5. Run the backend

From the project root (procurement-ai file):

```bash
uvicorn backend.main:app --reload --port 8000
```

The FastAPI backend will be available at:

```text
http://127.0.0.1:8000
```

API documentation:

```text
http://127.0.0.1:8000/docs
```

### 6. Run the frontend

Open another terminal, activate the virtual environment, and run:

```bash
chainlit run frontend/app.py -w --port 8001
```

Open the application at:

```text
http://localhost:8001
```

## Example Questions

You can ask ProcureAI questions such as:

- How many purchases were made in 2014?
- Which department spent the most in 2014?
- Who spent more in 2014: African American Museum, California or Controller, State?
- What are the top suppliers by total spending?
- How much did each department spend in a particular year?

You can also ask follow-up questions using the previous conversation context.

## API Usage

**Endpoint:**

```http
POST /ask
```

**Example request:**

```json
{
    "question": "How many purchases were made in 2014?",
    "conversation_history": []
}
```

The API returns a response containing:

- The original question.
- The interpreted question.
- The generated MongoDB aggregation pipeline.
- The query results.
- The natural-language answer.
- Execution timings.

## Security and Validation

ProcureAI includes safeguards around AI-generated database queries:

- MongoDB aggregation stages and operators are restricted through an allowlist.
- Generated pipelines are validated before execution.
- Database operations are intended to be read-only.
- API requests are subject to validation and rate limiting.
- Sensitive configuration values are stored in environment variables.

## Future Improvements

Potential improvements include:

- More advanced conversational memory.
- Improved handling of ambiguous questions.
- More sophisticated query validation.
- Data visualizations and interactive charts.
- Expanded procurement analytics.
- Deployment to a cloud hosting platform.

## Author

**Muntadher Madan Husain Asfoor**

Data Scientist | Physicist | Software Engineer

- [LinkedIn](https://linkedin.com/in/muntadher-asfoor/)
- [GitHub](https://github.com/MuntadherAsfoor)
