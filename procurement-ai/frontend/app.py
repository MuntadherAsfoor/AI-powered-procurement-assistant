
import chainlit as cl
from chainlit.input_widget import Switch
import json
import requests

API_URL = "http://localhost:8000/ask"
@cl.on_chat_start
async def start():
    #setting a debug mode switch in the settings panel
    settings = await cl.ChatSettings([
        Switch(
            id="debug_mode",
            label="Debug Mode",
            initial=False
        )
    ]).send()
    #store the debug mode setting in the user session for later use
    cl.user_session.set("debug_mode", settings["debug_mode"])
    cl.user_session.set("conversation_history", [])


@cl.on_settings_update
#update the debug mode setting in the user session when the settings panel is updated
async def update_settings(settings):
    cl.user_session.set("debug_mode", settings["debug_mode"])


@cl.on_message
async def main(message: cl.Message):
    #get the debug mode setting from the user session
    debug_mode = cl.user_session.get("debug_mode", False)
    try:
        history = cl.user_session.get("conversation_history", [])
        response = requests.post(
        API_URL,
        json={"question": message.content,
              "conversation_history": history[-6:]
              },
        timeout=120
        )

        response.raise_for_status()
        data = response.json()

    except requests.exceptions.Timeout:
        await cl.Message(
        content="The request took too long. Please try again."
        ).send()
        return

    except requests.exceptions.RequestException as e:

        if e.response is not None and e.response.status_code == 429:
            await cl.Message(
                content="You're sending requests too quickly! Please wait a minute before trying again."
            ).send()
            return

        if e.response is not None:
            try:
                error_message = e.response.json().get(
                "detail",
                "Something went wrong. Please try again."
                    )
            except ValueError:
                error_message = "Something went wrong. Please try again."
        else:
            error_message = "Unable to connect to the backend. Please try again."
        await cl.Message(content=f"Request failed:\n{error_message}").send()
        return
    
    await cl.Message(content=data["answer"]).send()

    history.append({
        "role": "user",
        "content": message.content
    })

    history.append({
        "role": "assistant",
        "content": data["answer"]
    })

    cl.user_session.set("conversation_history", history)

    if debug_mode:
        # Display interpreted question
        if data.get("interpreted_question"):
            await cl.Message(
            content=f"**Interpreted Question:**\n\n{data['interpreted_question']}"
            ).send()

    # Display generated pipeline
        if data.get("generated_pipeline"):
            pipeline = json.dumps(
                data["generated_pipeline"],
                indent=2
            )
    
            await cl.Message(
                content=f"**Generated MongoDB Pipeline:**\n\n```json\n{pipeline}\n```"
            ).send()
    
        # Display MongoDB results
        if data.get("result"):
            result = json.dumps(data["result"], indent=2)
    
            await cl.Message(
                content=f"**MongoDB Results:**\n\n```json\n{result}\n```"
            ).send()
    
        # Display execution timings
        timing = data.get("timing", {})
    
        if timing:
            timing_text = "\n".join(
                f"- **{name.replace('_', ' ').title()}:** {value}s"
                for name, value in timing.items()
            )
    
            await cl.Message(
                content=f"**Execution Times:**\n\n{timing_text}"
            ).send()
    