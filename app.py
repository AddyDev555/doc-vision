import os
from flask import Flask, render_template, request, send_file
from pdf2image import convert_from_path
from PIL import Image
import tempfile
import pytesseract
import google.generativeai as genai
from dotenv import load_dotenv

load_dotenv()

pytesseract.pytesseract.tesseract_cmd = r"C:\Program Files\Tesseract-OCR\tesseract.exe"
# Configure the Gemini API key from an environment variable
genai.configure(api_key=os.environ["GEMINI_API_KEY"])
os.environ["PATH"] += os.pathsep + r"C:\poppler\Library\bin"

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = "uploads"

if not os.path.exists("uploads"):
    os.makedirs("uploads")

def summarize_text(text):
    """Summarizes text using the Gemini API."""
    if not text:
        return "No text was extracted to summarize."
    try:
        model = genai.GenerativeModel('gemini-2.5-flash')
        response = model.generate_content(f"Summarize the following text:\n\n{text}")
        return response.text
    except Exception as e:
        return f"Could not generate summary. Error: {e}"

def ocr_image(image_path):
    return pytesseract.image_to_string(Image.open(image_path))

def ocr_pdf(pdf_path):
    pages = convert_from_path(pdf_path)
    text_output = ""
    pg = 1

    for page in pages:
        text = pytesseract.image_to_string(page)
        text_output += f"\n\n--- Page {pg} ---\n{text}"
        pg += 1
    return text_output

@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        file = request.files["file"]
        if not file:
            return render_template("index.html", text="", summary="", download=False)
        
        # Create a temporary file for the upload
        temp_file = tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1])
        try:
            file.save(temp_file.name)
            filename = temp_file.name
            temp_file.close() # Close handle before processing

            if filename.lower().endswith(".pdf"):
                extracted_text = ocr_pdf(filename)
            else:
                extracted_text = ocr_image(filename)
        finally:
            os.unlink(temp_file.name) # Ensure upload is deleted

        summary = summarize_text(extracted_text)

        # Create a temporary file for the output text
        with tempfile.NamedTemporaryFile(mode="w+", delete=False, encoding="utf-8", suffix=".txt") as output_file:
            output_file.write(extracted_text)
            output_filename = os.path.basename(output_file.name)

        return render_template("index.html", text=extracted_text, summary=summary, download=True, output_filename=output_filename)

    return render_template("index.html", text="", summary="", download=False)

@app.route("/download/<filename>")
def download_file(filename):
    temp_dir = os.path.dirname(tempfile.NamedTemporaryFile().name)
    file_path = os.path.join(temp_dir, filename)
    return send_file(file_path, as_attachment=True)

if __name__ == "__main__":
    app.run(debug=True)
    
