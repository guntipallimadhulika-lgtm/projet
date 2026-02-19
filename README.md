# ChromaStyle AI - Define Your Era

ChromaStyle AI is an advanced AI-powered fashion stylist that helps users discover their unique aesthetic, find their perfect color palette, and visualize outfits in real-time.

## 🚀 Features

### 01. The Scrutiny (Aesthetic Analysis)
- **AI-Driven Analysis**: Upload a photo to get an instant analysis of your face shape, skin tone, and undertones.
- **Personalized Recommendations**: Receive tailored advice on colors, fabrics, and styles that enhance your natural features.

### 02. Virtual Mirror (The Drip)
- **Real-Time Visualization**: Experiment with different outfits and styles in a virtual environment.
- **Style Evolution**: See how different aesthetics look on you before making a purchase.

### 03. AI Stylist Chat (The Collective)
- **Context-Aware Advice**: Chat with an AI stylist that knows your skin tone, body type, and style history.
- **Professional Guidance**: Get expert fashion tips, outfit ideas for specific occasions, and trend alerts.

## 🛠️ Tech Stack
- **Frontend**: HTML5, CSS3 (Custom Design System), JavaScript
- **Backend**: Flask (Python)
- **Database**: SQLite (SQLAlchemy)
- **AI Integration**: Groq API (Llama 3.3 70B)
- **Computer Vision**: OpenCV (Face/Skin Analysis)

## 📦 Installation

1.  **Clone the repository**
    ```bash
    git clone https://github.com/guntipallimadhulika-lgtm/projet.git
    cd projet
    ```

2.  **Create a virtual environment**
    ```bash
    python -m venv venv
    source venv/bin/activate  # On Windows: venv\Scripts\activate
    ```

3.  **Install dependencies**
    ```bash
    pip install -r requirements.txt
    ```

4.  **Set up environment variables**
    Create a `.env` file in the root directory and add your Groq API key:
    ```env
    GROQ_API_KEY=your_api_key_here
    SECRET_KEY=your_secret_key_here
    ```

5.  **Run the application**
    ```bash
    python app.py
    ```

## 📜 License
This project is licensed under the MIT License.
