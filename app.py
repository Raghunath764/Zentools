from flask import Flask, render_template, request, redirect, url_for,send_from_directory,session,send_file,jsonify,Response
import requests 
from docx import Document
import os
from pdf2docx import Converter
from pytube import YouTube
from googleapiclient.discovery import build
from PyPDF2 import PdfReader, PdfWriter
import pikepdf
import json
import re
import tempfile
import base64
from io import BytesIO
from PyPDF2 import PdfMerger
from PIL import Image,ImageOps,ImageFile
import math
from dicttoxml import dicttoxml
import xml.dom.minidom
import xmltodict
import uuid
import zipfile
import pymupdf
import shutil
import time
import cssutils
from bs4 import BeautifulSoup
import inflect
import string
import random
import secrets
import cssmin
import PyPDF2
import qrcode
from io import BytesIO
import base64
import pypdfium2 as pdfium
from pathlib import Path
import ntpath
from datetime import timedelta

app = Flask(__name__)
app.config['MAX_CONTENT_LENGTH'] = 50 * 1024 * 1024
app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(days=1)
app.secret_key = 'zentools_zentools@123'

ImageFile.LOAD_TRUNCATED_IMAGES = True
BASE_UPLOAD_DIR = 'uploads'
BASE_DOWNLOAD_DIR = 'downloads'
os.makedirs(BASE_UPLOAD_DIR, exist_ok=True)
os.makedirs(BASE_DOWNLOAD_DIR, exist_ok=True)
INACTIVITY_TIMEOUT = 3600
p = inflect.engine()

YOUTUBE_API_KEY = "AIzaSyDLdwAZ9M-42__M5kcxTZzr0UBFwnavGhY"
YOUTUBE_API_SERVICE_NAME = "youtube"
YOUTUBE_API_VERSION = "v3"
exchangerate_API_KEY = "393fc6c7489952ffe5f7d33b"

def convert_value(value, from_unit, to_unit, category):
    if category == 'length':
        if from_unit == 'm' and to_unit == 'km':
            return value / 1000
        elif from_unit == 'km' and to_unit == 'm':
            return value * 1000

    elif category == 'weight':
        if from_unit == 'kg' and to_unit == 'g':
            return value * 1000
        elif from_unit == 'g' and to_unit == 'kg':
            return value / 1000

    elif category == 'temperature':
        if from_unit == 'C' and to_unit == 'F':
            return (value * 9/5) + 32
        elif from_unit == 'F' and to_unit == 'C':
            return (value - 32) * 5/9
        elif from_unit == 'C' and to_unit == 'K':
            return value + 273.15
        elif from_unit == 'K' and to_unit == 'C':
            return value - 273.15

    return value
    
def get_exchange_rate(from_currency, to_currency):
    url = f"https://v6.exchangerate-api.com/v6/{exchangerate_API_KEY}/latest/{from_currency}"
    response = requests.get(url)
    data = response.json()
    
    if data['result'] == 'success':
        rates = data['conversion_rates']
        return rates.get(to_currency)
    return None
    
def delete_files_in_directory(directory):
    if os.path.exists(directory):
        for filename in os.listdir(directory):
            file_path = os.path.join(directory, filename)
            if os.path.isfile(file_path):
                os.remove(file_path)
            
def clean_inactive_user_directories():
    current_time = time.time()
    for root_dir in [BASE_UPLOAD_DIR, BASE_DOWNLOAD_DIR]:
        for user_dir in os.listdir(root_dir):
            user_dir_path = os.path.join(root_dir, user_dir)
            if os.path.isdir(user_dir_path):
                last_modified = os.path.getmtime(user_dir_path)
                if current_time - last_modified > INACTIVITY_TIMEOUT:
                    shutil.rmtree(user_dir_path, ignore_errors=True)

@app.route('/')
def home():
    
    user_id = session.get('user_id')
    if user_id:
        user_upload_dir = os.path.join(BASE_UPLOAD_DIR, user_id)
        user_download_dir = os.path.join(BASE_DOWNLOAD_DIR, user_id)
        
        delete_files_in_directory(user_upload_dir)
        delete_files_in_directory(user_download_dir)
    
    return render_template('home.html')
    
@app.before_request
def setup_user_session():
    if 'user_id' not in session:
        session['user_id'] = str(uuid.uuid4())
    
    user_id = session['user_id']
    os.makedirs(os.path.join(BASE_UPLOAD_DIR, user_id), exist_ok=True)
    os.makedirs(os.path.join(BASE_DOWNLOAD_DIR, user_id), exist_ok=True)
    
    clean_inactive_user_directories()
    
@app.errorhandler(404)
def page_not_found(e):
    return render_template('404.html'), 404
    
@app.errorhandler(413)
def request_entity_too_large(error):
    return render_template('413.html'), 413
    
@app.route('/health',methods=['GET'])
def health():
    return {"status": "ok","application": "ZenTools"},200
    
@app.route('/about_us')
def about_us():
    return render_template('about_us.html')
    
@app.route('/contact_us')
def contact_us():
    return render_template('contact_us.html')
    
@app.route('/submit_contact',methods=['GET', 'POST'])
def submit_contact():
    return render_template('contact_us.html')

@app.before_request
def make_session_permanent():
    session.permanent = True
    
@app.route('/unit_conversion')
def unit_conversion():
    return render_template('unit_conversion.html',show_features=True)

@app.route('/convert_unit', methods=['POST'])
def convert_unit():
    category = request.form['category']
    from_unit = request.form['from_unit']
    to_unit = request.form['to_unit']
    value = float(request.form['value'])

    result = convert_value(value, from_unit, to_unit, category)

    return render_template('unit_conversion.html', result=result, value=value, from_unit=from_unit, to_unit=to_unit)

@app.route('/currency_conversion')
def currency_conversion():
    return render_template('currency_conversion.html',show_features=True)

@app.route('/convert_currency', methods=['POST'])
def convert_currency():
    amount = float(request.form['amount'])
    from_currency = request.form['from_currency']
    to_currency = request.form['to_currency']
    
    exchange_rate = get_exchange_rate(from_currency, to_currency)
    
    if exchange_rate:
        converted_amount = amount * exchange_rate
        return render_template('currency_conversion.html', converted_amount=converted_amount, amount=amount, from_currency=from_currency, to_currency=to_currency,show_features=True)
    else:
        return render_template('currency_conversion.html', error="Currency conversion failed. Please try again.",show_features=True)
        
@app.route('/pdf_to_word', methods=['GET', 'POST'])
def pdf_to_word():
    docx_filename = None
    user_id = session['user_id']
    if request.method == 'POST':
        if 'pdf_file' not in request.files:
            return "No file uploaded", 400

        pdf_file = request.files['pdf_file']
        if pdf_file and pdf_file.filename.lower().endswith('.pdf'):
            upload_folder = os.path.join(BASE_UPLOAD_DIR, user_id)
            if not os.path.exists(upload_folder):
                os.makedirs(upload_folder)

            pdf_path = os.path.join(upload_folder, pdf_file.filename)
            print("Path",pdf_path)
            pdf_file.save(pdf_path)

            docx_filename = pdf_file.filename.rsplit('.', 1)[0] + '.docx'
            downloads_folder = os.path.join(BASE_DOWNLOAD_DIR, user_id)
            if not os.path.exists(downloads_folder):
                os.makedirs(downloads_folder)

            docx_path = os.path.join(downloads_folder, docx_filename)
            try:
                converter = Converter(pdf_path)
                converter.convert(docx_path, start=0, end=None)
                converter.close()
            except Exception as e:
                return f"Error during conversion: {str(e)}", 500

    return render_template('pdf_to_word.html', docx_filename=docx_filename,show_features=True)
       
@app.route('/word_to_pdf', methods=['GET', 'POST'])
def word_to_pdf():
    docx_filename = None
    user_id = session['user_id']
    if request.method == 'POST':
        try:
            from docx2pdf import convert
        except ImportError:
            return "Word to PDF conversion is not supported on this server.", 501

        docx_file = request.files['docx_file']
        if docx_file and docx_file.filename.endswith('.docx'):
            docx_filename = docx_file.filename
            docx_path = os.path.join(BASE_UPLOAD_DIR, user_id, docx_filename)
            docx_file.save(docx_path)

            try:
                pdf_filename = docx_filename.replace('.docx', '.pdf')
                pdf_path = os.path.join(BASE_DOWNLOAD_DIR, user_id, pdf_filename)
                convert(docx_path, pdf_path)
                return render_template('word_to_pdf.html', pdf_filename=pdf_filename)
            except Exception as e:
                return f"Error during conversion: {str(e)}"
        else:
            return "Invalid file format. Please upload a .docx file."

    return render_template('word_to_pdf.html', docx_filename=docx_filename, show_features=True)

@app.route('/download/<filename>')
def download_file(filename):
    user_id = session['user_id']
    return send_from_directory(os.path.join(BASE_DOWNLOAD_DIR, user_id), filename, as_attachment=True)
    
@app.route('/youtube_tags', methods=['GET', 'POST'])
def youtube_tags():
    tags = None 
    error = None 
    video_title = None 
    video_thumbnail = None

    if request.method == 'POST':
        video_url = request.form.get('video_url') 
        
        if video_url:
            try:
                
                video_id = extract_video_id(video_url)
                if not video_id:
                    error = "Error: please enter a valid YouTube video URL"
                else:
                    
                    youtube = build(YOUTUBE_API_SERVICE_NAME, YOUTUBE_API_VERSION, developerKey=YOUTUBE_API_KEY)
                    response = youtube.videos().list(part="snippet", id=video_id).execute()
                    tags = response['items'][0]['snippet'].get('tags', [])
                    video_title = response['items'][0]['snippet']['title']
                    video_thumbnail = response['items'][0]['snippet']['thumbnails']['high']['url']
                    
                    if not tags:
                        error = "No tags found for this video."
            except Exception as e:
                error = "Unable to fetch tags for this video. Please check the URL or try again later."

    return render_template('youtube_tags.html', tags=tags, error=error,title=video_title, thumbnail=video_thumbnail,show_features=True)

def extract_video_id(url):
    if "v=" in url:
        return url.split("v=")[-1].split("&")[0]
    elif "youtu.be/" in url:
        return url.split("youtu.be/")[-1].split("?")[0]
    else:
        return None
        
@app.route('/protect_pdf', methods=['GET', 'POST'])
def protect_pdf():
    encrypted_pdf_path = None
    error = None
    user_id = session['user_id']
    if request.method == 'POST':
        pdf_file = request.files.get('pdf_file')
        password = request.form.get('password')

        if not pdf_file:
            error = "Please upload a PDF file."
        elif not password:
            error = "Please provide the password to unlock the PDF."
        elif not pdf_file.filename.lower().endswith('.pdf'):
            error = "Uploaded file is not a valid PDF."
        else:
            pdf_file = request.files['pdf_file']
            if pdf_file and pdf_file.filename.lower().endswith('.pdf'):
                upload_folder = os.path.join(BASE_UPLOAD_DIR, user_id)
                if not os.path.exists(upload_folder):
                    os.makedirs(upload_folder)

                pdf_path = os.path.join(upload_folder, pdf_file.filename)
                filename = pdf_file.filename
                pdf_file.save(pdf_path)
            try:
                encrypted_pdf_path = encrypt_pdf(pdf_path, password, filename)
            except Exception as e:
                print(e)
                error = "There is an issue while encrypting the PDF. Please try again later."

    return render_template('protect_pdf.html', encrypted_pdf_path=encrypted_pdf_path, error=error,show_features=True)


def encrypt_pdf(pdf_path, password, filename):
    user_id = session['user_id']
    reader = PdfReader(pdf_path)
    writer = PdfWriter()

    for page_num in range(len(reader.pages)):
        page = reader.pages[page_num]
        writer.add_page(page)

    encrypted_pdf_filename = f"encrypted_{filename}"
    encrypted_pdf_path = os.path.join(os.path.join(BASE_DOWNLOAD_DIR, user_id), encrypted_pdf_filename)
    
    with open(encrypted_pdf_path, 'wb') as encrypted_file:
        writer.encrypt(password)
        writer.write(encrypted_file)

    return encrypted_pdf_filename
    
@app.route('/unlock_pdf', methods=['GET', 'POST'])
def unlock_pdf():
    processed_pdf_filename = None
    error = None
    user_id = session['user_id']

    if request.method == 'POST':
        pdf_file = request.files.get('pdf_file')
        password = request.form.get('password')

        if not pdf_file:
            error = "Please upload a PDF file."
        elif not password:
            error = "Please provide the password to unlock the PDF."
        elif not pdf_file.filename.lower().endswith('.pdf'):
            error = "Uploaded file is not a valid PDF."
        else:
            pdf_path = os.path.join(os.path.join(BASE_UPLOAD_DIR, user_id), pdf_file.filename)
            pdf_file.save(pdf_path)

            processed_pdf_filename = f"unlocked_{pdf_file.filename}"
            processed_pdf_path = os.path.join(os.path.join(BASE_DOWNLOAD_DIR, user_id), processed_pdf_filename)

            try:
                with pikepdf.open(pdf_path, password=password) as pdf:
                    pdf.save(processed_pdf_path)
            except pikepdf.PasswordError:
                error = "Incorrect password. Please try again with the correct password."
            except Exception as e:
                error = "There is an issue while decrypting the PDF. Please try again later."

    return render_template('unlock_pdf.html',processed_pdf_filename=processed_pdf_filename,error=error,show_features=True)

@app.route('/jsonformatter', methods=['GET', 'POST'])
def jsonformatter():
    formatted_json = None
    error_message = None
    json_input = ''

    if request.method == 'POST':
        json_input = request.form.get('json_input')

        if json_input:
            try:
                parsed_json = json.loads(json_input)
            except json.JSONDecodeError:
                try:
                    corrected_json_input = json_input.strip()

                    corrected_json_input = re.sub(
                        r"(?<![\[{,])\s*([a-zA-Z_][\w]*)\s*:(?![^\[{])", r'"\1":', corrected_json_input
                    )
                    
                    corrected_json_input = corrected_json_input.replace("'", '"')
                    corrected_json_input = corrected_json_input.replace("False", 'false').replace("True", 'true').replace("None", '"None"')
                    
                    corrected_json_input = re.sub(r",(\s*[\]}\]])", r"\1", corrected_json_input)

                    parsed_json = json.loads(corrected_json_input)
                except json.JSONDecodeError as e:
                    error_message = "Invalid JSON please enter valid JSON"
                    parsed_json = None

            if parsed_json:
                formatted_json = json.dumps(parsed_json, indent=3)
        else:
            error_message = "Please enter JSON data."

    return render_template('jsonformatter.html', formatted_json=formatted_json, error_message=error_message,json_input=json_input,show_features=True)

@app.route('/merge_pdf', methods=['GET', 'POST'])
def merge_pdf():
    merged_pdf_filename = None
    user_id = session['user_id']
    if request.method == 'POST':
        files = request.files.getlist('pdf_files')
        if len(files) < 2:
            return "Please upload at least two PDF files."

        filenames = []
        for file in files:
            filename = os.path.join(os.path.join(BASE_UPLOAD_DIR, user_id), file.filename)
            file.save(filename)
            filenames.append(filename)

        
        merged_pdf_filename = 'Zentools_merged.pdf'
        merged_pdf = os.path.join(os.path.join(BASE_DOWNLOAD_DIR, user_id),merged_pdf_filename )
        merger = PdfMerger()
        for filename in filenames:
            merger.append(filename)
        merger.write(merged_pdf)
        merger.close()

        return render_template('merge_pdf.html', merged_pdf_filename=merged_pdf_filename,show_features=True)

    return render_template('merge_pdf.html',show_features=True)
    
@app.route('/image_to_base64', methods=['GET', 'POST'])
def image_to_base64():
    base64_string = None
    if request.method == 'POST' and 'image_file' in request.files:
        image_file = request.files['image_file']

        if image_file and image_to_base64_allowed_file(image_file.filename):
            img = image_file.read()
            base64_string = base64.b64encode(img).decode('utf-8')
            
    return render_template('image_to_base64.html', base64_string=base64_string,show_features=True)

def image_to_base64_allowed_file(filename):
    ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS
    

@app.route('/base64_to_image', methods=['GET', 'POST'])
def base64_to_image():
    image_path = None
    filename = None
    error_message = None
    user_id = session['user_id']
    if request.method == 'POST' and 'base64_string' in request.form:
        base64_string = request.form['base64_string'].strip()
        try:
            if base64_string.startswith("data:image"):
                base64_string = base64_string.split(",", 1)[1]

            img_data = base64.b64decode(base64_string)

            filename = "decoded_image.jpg"
            image_path = os.path.join(os.path.join(BASE_DOWNLOAD_DIR, user_id), filename)
            with open(image_path, 'wb') as f:
                f.write(img_data)

        except Exception as e:
            error_message = "Please enter a valid Base64 string."

    return render_template('base64_to_image.html',image_path=image_path,filename=filename,error_message=error_message,show_features=True)
    
    
@app.route('/compress_image', methods=['GET', 'POST'])
def compress_image():
    compressed_image_path = None
    error_message = None
    compressed_image_filename = None
    user_id = session['user_id']
    if request.method == 'POST' and 'image_file' in request.files:
        image_file = request.files['image_file']
        
        if image_file:
            try:
                file_extension = image_file.filename.rsplit('.', 1)[1].lower()

                if file_extension == 'jpg' or file_extension == 'jpeg':
                    pil_format = 'JPEG'
                else:
                    pil_format = file_extension.upper()

                img = Image.open(image_file)
                
                width, height = img.size
                new_size = (width//2, height//2)
                img = img.resize(new_size)
                
                compressed_image_filename = f'compressed_image.{file_extension}'
                compressed_image_path = os.path.join(os.path.join(BASE_DOWNLOAD_DIR, user_id), f'compressed_image.{file_extension}')
                
                img.save(compressed_image_path, format=pil_format, quality=50,optimize=True)
                
            except Exception as e:
                error_message = "There is an issue while compressing the uploaded image."

    return render_template('compress_image.html', compressed_image_path=compressed_image_path, error_message=error_message,compressed_image_filename=compressed_image_filename,show_features=True)
    
    
@app.route('/invert_image', methods=['GET', 'POST'])
def invert_image():
    inverted_image_path = None
    error_message = None
    inverted_image_filename = None
    user_id = session['user_id']
    if request.method == 'POST' and 'image_file' in request.files:
        image_file = request.files['image_file']
        
        if image_file:
            try:
                file_extension = image_file.filename.rsplit('.', 1)[1].lower()

                img = Image.open(image_file).convert('RGB')
                
                inverted_img = ImageOps.invert(img)
                
                inverted_image_filename = f'inverted_image.{file_extension}'
                inverted_image_path = os.path.join(os.path.join(BASE_DOWNLOAD_DIR, user_id), inverted_image_filename)
                
                inverted_img.save(inverted_image_path)
                
            except Exception as e:
                error_message = "There is an issue while inverting the uploaded image."

    return render_template('invert_image.html',inverted_image_path=inverted_image_path,error_message=error_message,inverted_image_filename=inverted_image_filename,show_features=True)
    
    
@app.route('/convert_to_black_and_white', methods=['GET', 'POST'])
def convert_to_black_and_white():
    bw_image_path = None
    error_message = None
    bw_image_filename = None
    user_id = session['user_id']
    if request.method == 'POST' and 'image_file' in request.files:
        image_file = request.files['image_file']
        
        if image_file:
            try:
                file_extension = image_file.filename.rsplit('.', 1)[1].lower()

                img = Image.open(image_file)
                
                bw_img = img.convert('L')
                
                bw_image_filename = f'bw_image.{file_extension}'
                bw_image_path = os.path.join(os.path.join(BASE_DOWNLOAD_DIR, user_id), bw_image_filename)
                
                bw_img.save(bw_image_path)
                
            except Exception as e:
                error_message = "There is an issue while converting the uploaded image to black and white."

    return render_template('convert_to_black_and_white.html',bw_image_path=bw_image_path,error_message=error_message,bw_image_filename=bw_image_filename,show_features=True)
    
    
@app.route('/youtube_thumbnail_grabber', methods=['GET', 'POST'])
def youtube_thumbnail_grabber():
    error = None
    video_title = None
    thumbnail_urls = {}
    thumbnail_filenames = {}
    user_id = session['user_id']
    if request.method == 'POST':
        video_url = request.form.get('video_url')
        
        if video_url:
            try:
                video_id = extract_video_id(video_url)
                if not video_id:
                    error = "Error: please enter a valid YouTube video URL"
                else:
                    youtube = build(YOUTUBE_API_SERVICE_NAME, YOUTUBE_API_VERSION, developerKey=YOUTUBE_API_KEY)
                    response = youtube.videos().list(part="snippet", id=video_id).execute()
                    video_title = response['items'][0]['snippet']['title']
                    thumbnails = response['items'][0]['snippet']['thumbnails']

                    all_thumbnails = {
                        'HD': thumbnails.get('maxres', {}),
                        'Standard': thumbnails.get('standard', {}),
                        'High': thumbnails.get('high', {}),
                        'Medium': thumbnails.get('medium', {}),
                    }

                    for size, thumbnail in all_thumbnails.items():
                        if thumbnail:
                            thumbnail_urls[size] = thumbnail['url']
                            thumbnail_filename = f'{video_id}_{size}.jpg'
                            thumbnail_filenames[size] = thumbnail_filename
                            file_path = os.path.join(os.path.join(BASE_DOWNLOAD_DIR, user_id), thumbnail_filename)
                            img_response = requests.get(thumbnail_urls[size])
                            if img_response.status_code == 200:
                                with open(file_path, 'wb') as f:
                                    f.write(img_response.content)
                            else:
                                error = "Unable to fetch the thumbnail image."
                    if not thumbnail_urls:
                        error = "No thumbnails found for this video."
            except Exception as e:
                error = "Unable to fetch thumbnail for this video. Please check the URL or try again later."

    return render_template('youtube_thumbnail_grabber.html', error=error, title=video_title, thumbnail_urls=thumbnail_urls,thumbnail_filenames=thumbnail_filenames,show_features=True)


@app.route('/convert_jpg_to_png', methods=['GET', 'POST'])
def convert_jpg_to_png():
    png_image_path = None
    error_message = None
    png_image_filename = None
    user_id = session['user_id']
    if request.method == 'POST' and 'image_file' in request.files:
        image_file = request.files['image_file']
        
        if image_file:
            try:
                file_extension = image_file.filename.rsplit('.', 1)[1].lower()

                if file_extension != 'jpg' and file_extension != 'jpeg':
                    error_message = "Only JPG or JPEG files are allowed for conversion."
                    return render_template('convert_jpg_to_png.html', error_message=error_message)
                
                img = Image.open(image_file)
                
                png_image_filename = f'{os.path.splitext(image_file.filename)[0]}.png'
                png_image_path = os.path.join(os.path.join(BASE_DOWNLOAD_DIR, user_id), png_image_filename)
                
                img.save(png_image_path, 'PNG')
                
            except Exception as e:
                error_message = "There is an issue while converting the JPG image to PNG."

    return render_template('convert_jpg_to_png.html', png_image_path=png_image_path, error_message=error_message, png_image_filename=png_image_filename,show_features=True)

@app.route('/convert_png_to_jpg', methods=['GET', 'POST'])
def convert_png_to_jpg():
    jpg_image_path = None
    error_message = None
    jpg_image_filename = None
    user_id = session['user_id']
    if request.method == 'POST' and 'image_file' in request.files:
        image_file = request.files['image_file']
        
        if image_file:
            try:
                file_extension = image_file.filename.rsplit('.', 1)[1].lower()
                if file_extension != 'png':
                    error_message = "Only PNG files are allowed for conversion."
                    return render_template('convert_png_to_jpg.html', error_message=error_message)
                
                img = Image.open(image_file)
                
                jpg_image_filename = f'{os.path.splitext(image_file.filename)[0]}.jpg'
                jpg_image_path = os.path.join(os.path.join(BASE_DOWNLOAD_DIR, user_id), jpg_image_filename)
                
                if img.mode in ("RGBA", "P"): 
                    img = img.convert("RGB")
                
                img.save(jpg_image_path, 'JPEG')
                
            except Exception as e:
                error_message = "There is an issue while converting the PNG image to JPG."

    return render_template('convert_png_to_jpg.html', jpg_image_path=jpg_image_path, error_message=error_message, jpg_image_filename=jpg_image_filename,show_features=True)


@app.route('/convert_webp_to_jpg', methods=['GET', 'POST'])
def convert_webp_to_jpg():
    jpg_image_path = None
    error_message = None
    jpg_image_filename = None
    user_id = session['user_id']
    if request.method == 'POST' and 'image_file' in request.files:
        image_file = request.files['image_file']
        
        if image_file:
            try:
                file_extension = image_file.filename.rsplit('.', 1)[1].lower()

                if file_extension != 'webp':
                    error_message = "Only WEBP files are allowed for conversion."
                    return render_template('convert_webp_to_jpg.html', error_message=error_message)
                
                img = Image.open(image_file)
                
                jpg_image_filename = f'{os.path.splitext(image_file.filename)[0]}.jpg'
                jpg_image_path = os.path.join(os.path.join(BASE_DOWNLOAD_DIR, user_id), jpg_image_filename)
                
                if img.mode in ("RGBA", "P"): 
                    img = img.convert("RGB")
                
                img.save(jpg_image_path, 'JPEG')
                
            except Exception as e:
                error_message = "There is an issue while converting the WEBP image to JPG."

    return render_template('convert_webp_to_jpg.html', jpg_image_path=jpg_image_path, error_message=error_message, jpg_image_filename=jpg_image_filename,show_features=True)
    
    
@app.route('/convert_jpgs_to_pdf', methods=['GET', 'POST'])
def convert_jpgs_to_pdf():
    pdf_file_path = None
    error_message = None
    pdf_filename = None
    user_id = session['user_id']
    if request.method == 'POST' and 'image_files' in request.files:
        image_files = request.files.getlist('image_files') 

        if image_files:
            try:
                images = []
                base_name = os.path.splitext(image_files[0].filename)[0]

                for image_file in image_files:
                    file_extension = image_file.filename.rsplit('.', 1)[1].lower()

                    if file_extension not in ['jpg', 'jpeg']:
                        error_message = "Only JPG or JPEG files are allowed for conversion."
                        return render_template('convert_jpgs_to_pdf.html', error_message=error_message)
                        
                    img = Image.open(image_file)

                    if img.mode in ("RGBA", "P"):
                        img = img.convert("RGB")

                    images.append(img)

                pdf_filename = f"{base_name}.pdf"
                pdf_file_path = os.path.join(os.path.join(BASE_DOWNLOAD_DIR, user_id), pdf_filename)

                images[0].save(pdf_file_path, "PDF", resolution=100.0, save_all=True, append_images=images[1:])

            except Exception as e:
                error_message = "There was an issue while converting the JPG images to PDF."
                print(e)

    return render_template('convert_jpgs_to_pdf.html', pdf_file_path=pdf_file_path, error_message=error_message, pdf_filename=pdf_filename,show_features=True)
    
    
@app.route('/convert_json_to_xml', methods=['GET', 'POST'])
def convert_json_to_xml():
    xml_data = ''
    error_message = ''
    json_data = ''
    
    if request.method == 'POST':
        json_data = request.form.get('json_data')
        try:
            data_dict = json.loads(json_data)
            xml_data = dicttoxml(data_dict, ids=False).decode()
        except Exception as e:
            error_message = f"There is an issue while converting to XML. Please check your json."
        
    return render_template('convert_json_to_xml.html', xml_data=xml_data, error_message=error_message,json_data=json_data,show_features=True)
    
@app.route('/json_minify', methods=['GET', 'POST'])
def json_minify():
    json_data = ''
    minified_json = ''
    error_message = ''

    if request.method == 'POST':
        json_data = request.form.get('json_data')
        try:
            minified_json = json.dumps(json.loads(json_data), separators=(',', ':'))
        except Exception as e:
            print(f"Error while minifying JSON: {str(e)}")
            error_message = "There is an issue with your JSON input. Please check and try again."

    return render_template('json_minify.html', json_data=json_data, minified_json=minified_json, error_message=error_message,show_features=True)
    
 
def beautify_css(css_data):
    try:
        css_parser = cssutils.parseString(css_data)
        beautified_css = ""
        for rule in css_parser:
            selector = rule.selectorText
            properties = rule.style
            beautified_css += f"{selector} {{\n"
            for property in properties:
                beautified_css += f"    {property.name}: {property.value};\n"
            beautified_css += "}\n\n"
        
        return beautified_css.strip()
    except Exception as e:
        return None

        
@app.route('/css_beautify', methods=['GET', 'POST'])
def css_beautify():
    css_data = ''
    beautified_css = ''
    error_message = ''

    if request.method == 'POST':
        if 'css_data' in request.form:
            css_data = request.form.get('css_data')
            beautified_css = beautify_css(css_data)
            if not beautified_css:
                error_message = "There is an issue with your CSS input. Please check and try again."

    return render_template('css_beautify.html', css_data=css_data, beautified_css=beautified_css, error_message=error_message,show_features=True)
    
    
@app.route('/html_beautify', methods=['GET', 'POST'])
def html_beautify():
    html_data = ''
    beautified_html = ''
    error_message = ''
    
    if request.method == 'POST':
        html_data = request.form.get('html_data')
        try:
            if html_data:
                soup = BeautifulSoup(html_data, 'html.parser')
                beautified_html = soup.prettify()
            else:
                error_message = "No HTML input provided."
        except:
            error_message = "There is an issue with your HTML input. Please check and try again."
            
    return render_template('html_beautify.html', html_data=html_data, beautified_html=beautified_html, error_message=error_message,show_features=True)
    

@app.route('/Character_counter')
def Character_counter():
    return render_template('Character_counter.html',show_features=True)

@app.route('/count_Character', methods=['POST'])
def count_Character():
    text = request.json.get('text', '')
    char_count = len(text)
    word_count = len(text.split())
    return jsonify({
        'char_count': char_count,
        'word_count': word_count
    })
    
@app.route('/number_to_words')
def number_to_words():
    return render_template('number_to_words.html',show_features=True)

@app.route('/convert_in_words', methods=['POST'])
def convert_in_words():
    number = request.json.get('number', '').replace(',', '')
    try:
        number_in_words = p.number_to_words(int(number)).replace(',', '')
        number_in_words = ' '.join(word.capitalize() for word in number_in_words.replace('-', ' ').split())
    except ValueError:
        number_in_words = "Invalid input"
    return jsonify({
        'number_in_words': number_in_words
    })
    

@app.route('/password-generator')
def password_generator():
    return render_template('password_generator.html',show_features=True)

@app.route('/generate-password', methods=['POST'])
def generate_password():
    data = request.json
    length = int(data.get('length', 12))

    if length < 8 or length > 48:
        return jsonify({'password': 'Password length must be between 8 and 48 characters!'}), 400

    lowercase = string.ascii_lowercase
    uppercase = string.ascii_uppercase
    numbers = string.digits
    symbols = string.punctuation

    password_characters = ""
    if data.get('lowercase'):
        password_characters += lowercase
    if data.get('uppercase'):
        password_characters += uppercase
    if data.get('numbers'):
        password_characters += numbers
    if data.get('symbols'):
        password_characters += symbols

    if not password_characters:
        return jsonify({'password': 'No criteria selected!'}), 400

    password = ''.join(secrets.choice(password_characters) for _ in range(length))

    return jsonify({'password': password})
    
@app.route('/lowercase_text')
def lowercase_text():
    return render_template('lowercase.html',show_features=True)
    
@app.route('/uppercase_text')
def uppercase_text():
    return render_template('uppercase.html',show_features=True)
    
    
@app.route('/rotate_pdf', methods=['GET', 'POST'])
def rotate_pdf():
    processed_pdf_filename = None
    error = None
    user_id = session.get('user_id', 'default')
    user_upload_dir = os.path.join(BASE_UPLOAD_DIR, user_id)
    user_download_dir = os.path.join(BASE_DOWNLOAD_DIR, user_id)

    os.makedirs(user_upload_dir, exist_ok=True)
    os.makedirs(user_download_dir, exist_ok=True)

    if request.method == 'POST':
        pdf_file = request.files.get('pdf_file')
        rotation = request.form.get('rotation')

        if not pdf_file:
            error = "Please upload a PDF file."
        elif not pdf_file.filename.lower().endswith('.pdf'):
            error = "Uploaded file is not a valid PDF."
        elif not rotation:
            error = "Please select a rotation option."
        else:
            pdf_path = os.path.join(user_upload_dir, pdf_file.filename)
            pdf_file.save(pdf_path)

            processed_pdf_filename = f"rotated_{pdf_file.filename}"
            processed_pdf_path = os.path.join(user_download_dir, processed_pdf_filename)

            try:
                from PyPDF2 import PdfReader, PdfWriter
                reader = PdfReader(pdf_path)
                writer = PdfWriter()

                for page in reader.pages:
                    if rotation == '90_right':
                        page.rotate(90)
                    elif rotation == '90_left':
                        page.rotate(-90)
                    elif rotation == '180':
                        page.rotate(180)
                    writer.add_page(page)

                with open(processed_pdf_path, 'wb') as output_file:
                    writer.write(output_file)
            except Exception as e:
                error = "There was an issue rotating the PDF. Please try again later."

    return render_template('rotate_pdf.html',processed_pdf_filename=processed_pdf_filename,error=error,show_features=True)
    
    
@app.route('/css_minify', methods=['GET', 'POST'])
def css_minify():
    css_data = ''
    minified_css = ''
    error_message = ''

    if request.method == 'POST':
        css_data = request.form.get('css_data')
        try:
            minified_css = cssmin.cssmin(css_data)
        except Exception as e:
            print(f"Error while minifying CSS: {str(e)}")
            error_message = "There is an issue with your CSS input. Please check and try again."

    return render_template('css_minify.html', css_data=css_data, minified_css=minified_css, error_message=error_message, show_features=True)
    
    
@app.route('/split_pdf', methods=['GET', 'POST'])
def split_pdf():
    processed_pdf_filename = None
    error = None
    user_id = session.get('user_id', 'default')
    user_upload_dir = os.path.join(BASE_UPLOAD_DIR, user_id)
    user_download_dir = os.path.join(BASE_DOWNLOAD_DIR, user_id)

    if request.method == 'POST':
        pdf_file = request.files.get('pdf_file')
        range_type = request.form.get('range_type')
        from_page = request.form.get('from_page')
        to_page = request.form.get('to_page')
        single_page = request.form.get('single_page')

        if not pdf_file:
            error = "Please upload a PDF file."
        elif not pdf_file.filename.lower().endswith('.pdf'):
            error = "Uploaded file is not a valid PDF."
        elif range_type == 'custom_range' and (not from_page or not to_page):
            error = "Please specify both 'from' and 'to' pages for the custom range."
        elif range_type == 'fixed_range' and not single_page:
            error = "Please specify a page for the fixed range."
        else:
            pdf_path = os.path.join(user_upload_dir, pdf_file.filename)
            pdf_file.save(pdf_path)

            processed_pdf_filename = f"split_{pdf_file.filename}"
            processed_pdf_path = os.path.join(user_download_dir, processed_pdf_filename)

            try:
                reader = PdfReader(pdf_path)
                writer = PdfWriter()

                if range_type == 'custom_range':
                    start = int(from_page) - 1
                    end = int(to_page)
                    for page_number in range(start, end):
                        writer.add_page(reader.pages[page_number])
                elif range_type == 'fixed_range':
                    page_number = int(single_page) - 1
                    writer.add_page(reader.pages[page_number])

                with open(processed_pdf_path, 'wb') as output_file:
                    writer.write(output_file)
            except Exception as e:
                error = "There was an issue splitting the PDF. Please ensure the page range is valid and try again."

    return render_template('split_pdf.html', processed_pdf_filename=processed_pdf_filename, error=error, show_features=True)
    
@app.route("/edit_pdf_metadata", methods=["GET", "POST"])
def edit_pdf_metadata():
    metadata = {}
    processed_pdf_filename = None
    error = None
    pdf_filename = None
    user_id = session.get('user_id', 'default')
    user_upload_dir = os.path.join(BASE_UPLOAD_DIR, user_id)
    user_download_dir = os.path.join(BASE_DOWNLOAD_DIR, user_id)


    if request.method == "POST":
        if 'pdf_file' in request.files:
            pdf_file = request.files['pdf_file']
            if pdf_file.filename.lower().endswith('.pdf'):
                pdf_filename = pdf_file.filename
                pdf_file_path = os.path.join(user_upload_dir, pdf_filename)
                pdf_file.save(pdf_file_path)

                try:
                    with open(pdf_file_path, "rb") as file:
                        reader = PyPDF2.PdfReader(file)
                        metadata = reader.metadata
                except Exception as e:
                    error = f"Error reading PDF metadata: {e}"
            else:
                error = "Please upload a valid PDF file."

        elif 'edit_metadata' in request.form:
            pdf_filename = request.form['pdf_filename']
            updated_metadata = {key: request.form.get(key) for key in request.form.keys() if key != 'pdf_filename' and key != 'edit_metadata'}

            try:
                pdf_file_path = os.path.join(user_upload_dir, pdf_filename)
                with open(pdf_file_path, "rb") as file:
                    reader = PyPDF2.PdfReader(file)
                    writer = PyPDF2.PdfWriter()

                    new_metadata = reader.metadata.copy()

                    for key, value in updated_metadata.items():
                        new_metadata[key] = value

                    writer.add_metadata(new_metadata)
                    for page in reader.pages:
                        writer.add_page(page)

                    processed_pdf_filename = f"updated_{pdf_filename}"
                    processed_pdf_path = os.path.join(user_download_dir, processed_pdf_filename)

                    with open(processed_pdf_path, "wb") as output_pdf:
                        writer.write(output_pdf)

            except Exception as e:
                error = f"Error updating PDF metadata: {e}"


    return render_template("edit_pdf_metadata.html",metadata=metadata,pdf_filename=pdf_filename,error=error,processed_pdf_filename=processed_pdf_filename, show_features=True)
    
    
@app.route('/read_pdf_metadata', methods=['GET', 'POST'])
def read_pdf_metadata():
    if request.method == 'POST':
        pdf_file = request.files.get('pdf_file')
        user_id = session.get('user_id', 'default')
        user_upload_dir = os.path.join(BASE_UPLOAD_DIR, user_id)
        
        if pdf_file:
            pdf_filename = pdf_file.filename
            pdf_file_path = os.path.join(user_upload_dir, pdf_filename)
            pdf_file.save(pdf_file_path)
            
            pdf_reader = PyPDF2.PdfReader(pdf_file_path)
            metadata = pdf_reader.metadata
            
            return render_template('read_pdf_metadata.html', metadata=metadata, pdf_filename=pdf_filename, show_features=True)
    
    return render_template('read_pdf_metadata.html', show_features=True)
    
@app.route('/generate_qr', methods=['GET', 'POST'])
def generate_qr():
    qr_code_img = None
    error = None
    qr_code_filename = None
    user_id = session.get('user_id', 'default')
    user_download_dir = os.path.join(BASE_DOWNLOAD_DIR, user_id)

    if request.method == 'POST':
        data = request.form['data']
        
        if data:
            try:
                qr = qrcode.QRCode(version=1,error_correction=qrcode.constants.ERROR_CORRECT_L,box_size=10,border=4,)
                qr.add_data(data)
                qr.make(fit=True)

                img = qr.make_image(fill='black', back_color='white')

                img_byte_array = BytesIO()
                img.save(img_byte_array)
                img_byte_array.seek(0)

                qr_code_img = base64.b64encode(img_byte_array.getvalue()).decode('utf-8')
                
                qr_code_filename = "generated_qr_code.png"
                qr_code_path = os.path.join(user_download_dir, qr_code_filename)
                
                qr_code_filename = "generated_qr_code.png"
                with open(qr_code_path, 'wb') as f:
                    f.write(img_byte_array.getvalue())

            except Exception as e:
                error = f"There is a issue while generating QR Code"

    return render_template('generate_qr.html', qr_code_img=qr_code_img, error=error, show_features=True,qr_code_filename=qr_code_filename)

@app.route('/pdf_to_jpg', methods=['GET', 'POST'])
def pdf_to_jpg():
    error = None
    if request.method == 'POST':
        try:
            upload = request.files['pdf_file']
            name = os.path.splitext(upload.filename)[0]
            with pymupdf.open(stream=upload.read(), filetype='pdf') as doc:
                if doc.needs_pass:
                    error = "This PDF is password protected. Unlock it first."
                elif doc.page_count > 100:
                    error = "Please use a PDF with 100 pages or fewer."
                else:
                    images = [page.get_pixmap(dpi=150).tobytes('jpg') for page in doc]
                    if len(images) == 1:
                        return send_file(BytesIO(images[0]), mimetype='image/jpeg', as_attachment=True, download_name=f'{name}.jpg')
                    output = BytesIO()
                    with zipfile.ZipFile(output, 'w') as archive:
                        for number, data in enumerate(images, 1):
                            archive.writestr(f'page_{number}.jpg', data)
                    output.seek(0)
                    return send_file(output, mimetype='application/zip', as_attachment=True, download_name=f'{name}_images.zip')
        except Exception:
            error = "Could not convert this file. Please check that it is a valid PDF."
    return render_template('pdf_to_jpg.html', error=error, show_features=True)

@app.route('/resize_image', methods=['GET', 'POST'])
def resize_image():
    error = None
    if request.method == 'POST':
        try:
            upload = request.files['image_file']
            width = request.form.get('width', type=int)
            height = request.form.get('height', type=int)
            img = Image.open(upload)
            kind = img.format
            img = ImageOps.exif_transpose(img)
            if kind not in ('JPEG', 'PNG', 'WEBP'):
                error = "Please upload a JPG, PNG or WEBP image."
            elif not (width or height):
                error = "Enter a width, a height or both."
            else:
                width = width or max(1, round(img.width * height / img.height))
                height = height or max(1, round(img.height * width / img.width))
                if not (0 < width <= 8000 and 0 < height <= 8000):
                    error = "Width and height must be between 1 and 8000 pixels."
                else:
                    output = BytesIO()
                    img.resize((width, height), Image.LANCZOS).save(output, kind, quality=90)
                    output.seek(0)
                    name = os.path.splitext(upload.filename)[0]
                    ext = 'jpg' if kind == 'JPEG' else kind.lower()
                    return send_file(output, as_attachment=True, download_name=f'{name}_{width}x{height}.{ext}')
        except Exception:
            error = "Could not resize this image."
    return render_template('resize_image.html', error=error, show_features=True)

@app.route('/delete_pdf_pages', methods=['GET', 'POST'])
def delete_pdf_pages():
    error = None
    if request.method == 'POST':
        try:
            upload = request.files['pdf_file']
            reader = PdfReader(upload)
            total = len(reader.pages)
            remove = set()
            for part in request.form['pages'].split(','):
                start, _, end = part.partition('-')
                start, end = int(start), int(end or start)
                if not 1 <= start <= end <= total:
                    raise ValueError
                remove.update(range(start, end + 1))
            if len(remove) == total:
                error = "You can't delete every page."
            else:
                writer = PdfWriter()
                for number, page in enumerate(reader.pages, 1):
                    if number not in remove:
                        writer.add_page(page)
                output = BytesIO()
                writer.write(output)
                output.seek(0)
                return send_file(output, mimetype='application/pdf', as_attachment=True, download_name=f'edited_{upload.filename}')
        except ValueError:
            error = "Enter page numbers that exist in the PDF, such as 2, 4-6."
        except Exception:
            error = "Could not read this PDF. If it is password protected, unlock it first."
    return render_template('delete_pdf_pages.html', error=error, show_features=True)

@app.route('/remove_duplicates')
def remove_duplicates():
    return render_template('remove_duplicates.html', show_features=True)

CALCULATORS = {
    # slug: (title, description, icon, note, fields as (id, label, default, min, max, step))
    'sip': ('SIP Calculator', 'Estimate what a monthly investment could grow to.', 'currency_converter',
            'Assumes a fixed return and investment at the start of each month. Market returns are not guaranteed.',
            [('amount', 'Monthly investment (₹)', 5000, 1, 100000000, 'any'), ('rate', 'Expected yearly return (%)', 12, 0, 50, 'any'), ('years', 'Time period (years)', 10, 1, 50, 1)]),
    'bmi': ('BMI Calculator', 'Check your body mass index from height and weight.', 'unit_conversion',
            'For adults only. Health risk can rise at a lower BMI for many Asian adults (from 23). BMI is a screening figure, not a diagnosis.',
            [('weight', 'Weight (kg)', '', 20, 300, 'any'), ('height', 'Height (cm)', '', 100, 250, 'any')]),
    'gratuity': ('Gratuity Calculator', 'Estimate gratuity under India’s labour codes.', 'number_to_words',
            'An estimate for employers covered by gratuity law. Wages count as at least 50% of total pay. Exceptions apply (such as death or disability), and your employer may offer better terms. Tax is not calculated.',
            [('basic', 'Last monthly basic pay + DA (₹)', '', 1, 100000000, 'any'), ('total', 'Last monthly total pay (₹)', '', 1, 100000000, 'any'), ('years', 'Completed years of service', '', 0, 60, 1), ('months', 'Extra months', 0, 0, 11, 1)]),
    'loan': ('Loan Calculator', 'Work out the monthly EMI on a loan.', 'currency_converter',
            'Excludes processing fees and other charges. Your lender’s figure may differ.',
            [('amount', 'Loan amount (₹)', 500000, 1, 1000000000, 'any'), ('rate', 'Yearly interest rate (%)', 11, 0, 50, 'any'), ('months', 'Tenure (months)', 36, 1, 480, 1)]),
    'home-loan': ('Home Loan Calculator', 'Work out your home loan EMI after the down payment.', 'currency_converter',
            'Excludes fees, insurance, stamp duty and rate changes. Your lender’s figure may differ.',
            [('price', 'Property price (₹)', 5000000, 1, 10000000000, 'any'), ('down', 'Down payment (₹)', 1000000, 0, 10000000000, 'any'), ('rate', 'Yearly interest rate (%)', 8.5, 0, 30, 'any'), ('years', 'Tenure (years)', 20, 1, 40, 1)]),
}

@app.route('/calculator/<slug>')
def calculator(slug):
    if slug not in CALCULATORS:
        return render_template('404.html'), 404
    return render_template('calculator.html', slug=slug, calc=CALCULATORS[slug])

if __name__ == '__main__':
    app.run(debug=True)
