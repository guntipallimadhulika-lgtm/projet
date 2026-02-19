import os
import cv2
import numpy as np
from datetime import datetime
from flask import Flask, render_template, request, redirect, url_for, jsonify, flash
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_bcrypt import Bcrypt
from groq import Groq
from dotenv import load_dotenv

load_dotenv()

app = Flask(__name__)
app.secret_key = os.urandom(24)
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///chromastyle.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

db = SQLAlchemy(app)
bcrypt = Bcrypt(app)
login_manager = LoginManager(app)
login_manager.login_view = 'login'

# --- MODELS ---

class User(db.Model, UserMixin):
    id = db.Column(db.Integer, primary_key=True)
    email = db.Column(db.String(120), unique=True, nullable=False)
    username = db.Column(db.String(80), unique=True, nullable=False)
    password = db.Column(db.String(255), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    history = db.relationship('StyleHistory', backref='user', lazy=True)

class StyleHistory(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    face_shape = db.Column(db.String(50))
    skin_tone = db.Column(db.String(50))
    skin_hex = db.Column(db.String(10))
    recommendation = db.Column(db.Text)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))

# --- ROUTES ---

@app.route('/')
def home():
    if current_user.is_authenticated:
        return redirect(url_for('profile'))
    return redirect(url_for('login'))

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        
        # Bypass: Find or create user on the fly
        user = User.query.filter_by(email=email).first()
        if not user:
            username = email.split('@')[0]
            hashed_password = bcrypt.generate_password_hash('password').decode('utf-8')
            user = User(email=email, username=username, password=hashed_password)
            db.session.add(user)
            db.session.commit()
            
        login_user(user)
        return redirect(url_for('profile'))
            
    return render_template('login.html')

@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        email = request.form.get('email')
        username = request.form.get('username')
        password = request.form.get('password')
        
        # Bypass: Just log in if exists, or create
        user = User.query.filter_by(email=email).first()
        if not user:
            hashed_password = bcrypt.generate_password_hash(password).decode('utf-8')
            user = User(email=email, username=username, password=hashed_password)
            db.session.add(user)
            db.session.commit()
            
        login_user(user)
        return redirect(url_for('profile'))
            
    return render_template('signup.html')

@app.route('/logout')
@login_required
def logout():
    logout_user()
    return redirect(url_for('login'))

@app.route('/profile')
@login_required
def profile():
    user_history = StyleHistory.query.filter_by(user_id=current_user.id).order_by(StyleHistory.created_at.desc()).all()
    return render_template('profile.html', user=current_user, history=user_history)

@app.route('/scenario1', methods=['GET', 'POST'])
@login_required
def scenario1():
    if request.method == 'POST':
        if 'photo' not in request.files:
            return jsonify({"error": "No image uploaded"}), 400
        
        file = request.files['photo']
        img_bytes = file.read()
        nparr = np.frombuffer(img_bytes, np.uint8)
        image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
        
        if image is None:
            return jsonify({"error": "Invalid image format"}), 400

        try:
            face_shape, skin_tone_hex, category = analyze_face(image) 
        except Exception as e:
            return jsonify({"error": f"Analysis failed: {str(e)}"}), 500
        
        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key or api_key == "your_groq_api_key_here":
            ai_recommendation = (
                f"Based on your {category} skin tone and {face_shape} face shape, "
                "I recommend vibrant colors like emerald green or royal purple."
            )
        else:
            try:
                client = Groq(api_key=api_key)
                prompt = (
                    f"Our client has a '{category}' skin tone (Reference: {skin_tone_hex}) and a '{face_shape}' facial structure. "
                    "As their modern fashion mentor, curate a versatile capsule wardrobe selection (suitable for students, professionals, and daily life), "
                    "specific color palettes that boost confidence, and styling tips that are easy to follow. "
                    "Focus on inclusive, trend-aware advice that works for everyone. "
                    "Format the response with friendly headings and clear bullet points."
                )
                chat_completion = client.chat.completions.create(
                    messages=[
                        {"role": "system", "content": "You are the AI Stylist at ChromaStyle, a welcoming fashion-tech hub. Your advice is encouraging, modern, and accessible. You help people of all backgrounds feel their best every day."},
                        {"role": "user", "content": prompt},
                    ],
                    model="llama-3.3-70b-versatile",
                )
                ai_recommendation = chat_completion.choices[0].message.content
            except Exception as e:
                ai_recommendation = f"Error calling AI: {str(e)}"
        
        # Save to History
        history_entry = StyleHistory(
            user_id=current_user.id,
            face_shape=face_shape,
            skin_tone=category,
            skin_hex=skin_tone_hex,
            recommendation=ai_recommendation
        )
        db.session.add(history_entry)
        db.session.commit()
        
        return jsonify({
            "status": "success", 
            "face_shape": face_shape,
            "skin_tone": category,
            "skin_hex": skin_tone_hex,
            "recommendation": ai_recommendation
        })
    
    return render_template('scenario1.html')
@app.route('/chat', methods=['GET', 'POST'])
@login_required
def chat():
    # If it's a POST, we handle the chat logic
    if request.method == 'POST':
        data = request.json
        user_message = data.get('message')
        manual_skin_tone = data.get('manual_skin_tone')
        manual_body_type = data.get('manual_body_type')
        
        if not user_message:
            return jsonify({"error": "No message"}), 400

        # Get the latest style history for context, but prioritize manual overrides
        latest_history = StyleHistory.query.filter_by(user_id=current_user.id).order_by(StyleHistory.created_at.desc()).first()
        
        context_parts = []
        
        # Determine Skin Tone
        if manual_skin_tone:
            context_parts.append(f"Skin Tone: {manual_skin_tone} (Manual Override)")
        elif latest_history:
            context_parts.append(f"Skin Tone: {latest_history.skin_tone}")
            
        # Determine Body Type / Face Shape (combining for context)
        if manual_body_type:
             context_parts.append(f"Body Type: {manual_body_type} (Manual Override)")
        
        if latest_history:
             context_parts.append(f"Face Shape: {latest_history.face_shape}")

        context_str = ", ".join(context_parts)
        system_context = f"Context: The client has {context_str}. " if context_parts else ""

        api_key = os.environ.get("GROQ_API_KEY")
        if not api_key or api_key == "your_groq_api_key_here":
            return jsonify({"response": "I am currently offline. Please check back later for personalized styling advice."})

        try:
            client = Groq(api_key=api_key)
            messages = [
                {"role": "system", "content": f"You are the Professional AI Stylist at ChromaStyle. {system_context}Provide expert, sophisticated fashion advice. Maintain a polished, professional, and helpful tone."},
                {"role": "user", "content": user_message}
            ]
            
            chat_completion = client.chat.completions.create(
                messages=messages,
                model="llama-3.3-70b-versatile",
            )
            ai_response = chat_completion.choices[0].message.content
            return jsonify({"response": ai_response})
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    # GET returns the chat page
    latest_history = StyleHistory.query.filter_by(user_id=current_user.id).order_by(StyleHistory.created_at.desc()).first()
    return render_template('chat.html', user=current_user, latest_history=latest_history)

@app.route('/scenario2')
@login_required
def scenario2():
    return render_template('scenario2.html')

# --- PROCESSING FUNCTIONS ---

def analyze_face(image):
    face_cascade = cv2.CascadeClassifier(cv2.data.haarcascades + 'haarcascade_frontalface_default.xml')
    gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
    faces = face_cascade.detectMultiScale(gray, 1.1, 4)
    
    if len(faces) == 0:
        return "Not Detected", "#FFFFFF", "Unknown"

    (x, y, w, h) = faces[0]
    face_roi = image[y:y+h, x:x+w]
    
    ch, cw = face_roi.shape[:2]
    sample = face_roi[ch//3:2*ch//3, cw//3:2*cw//3]
    avg_color_bgr = np.mean(sample, axis=(0, 1))
    avg_color_rgb = avg_color_bgr[::-1].astype(int)
    hex_color = '#{:02x}{:02x}{:02x}'.format(*avg_color_rgb)
    
    brightness = np.mean(avg_color_rgb)
    if brightness > 180: category = "Fair"
    elif brightness > 120: category = "Medium"
    else: category = "Deep"

    aspect_ratio = w / h
    if aspect_ratio > 0.95: face_shape = "Round"
    elif aspect_ratio < 0.85: face_shape = "Oval"
    else: face_shape = "Structured"
        
    return face_shape, hex_color, category

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(host='0.0.0.0', port=5005, debug=True)
