from flask import Flask, request, jsonify
from flask_cors import CORS
from PIL import Image
import io, base64, re, json
from google import genai
from google.genai.types import Content, Part

app = Flask(__name__)
CORS(app)

client = genai.Client(api_key="AIzaSyADTDMi5ciFpM-t-svyymMXXiWHoV4wnXE")


def extract_json(text):
    match = re.search(r"\{.*\}", text, re.DOTALL)
    if match:   
        return json.loads(match.group(0))
    return {"buttons": []}


@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.json
    base64_img = data["image"].split(",")[1]

    img_bytes = base64.b64decode(base64_img)

    response = client.models.generate_content(
        model="gemini-2.5-flash",   # ✅ Correct model name
        contents=[
            Content(
                parts=[
                    Part.from_text(
                        text ="""
                        Detect all BUTTONS in this screenshot.
                        Return pure JSON like:
                        {
                            "buttons": [
                                {"text": "", "x": 0, "y": 0}
                            ]
                        }
                        """
                    ),
                    Part.from_bytes(
                        data=img_bytes,
                        mime_type="image/png"
                    )
                ]
            )
        ]
    )

    text = response.text
    print("AI raw:", text)

    return jsonify(extract_json(text))


if __name__ == "__main__":
    app.run(port=5000)
