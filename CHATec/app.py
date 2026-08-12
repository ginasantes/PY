from flask import Flask, render_template, request, jsonify
from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import CharacterTextSplitter
from langchain_huggingface import HuggingFaceEmbeddings
from langchain_community.vectorstores import FAISS
from pathlib import Path
import os
import sys
import re

# Configuración de entorno
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
os.environ['TOKENIZERS_PARALLELISM'] = 'false'

app = Flask(__name__, static_folder='static', template_folder='templates')

# Ruta absoluta confirmada al PDF
PDF_PATH = Path(r"C:\Users\SANTESOLARTEGEORGINA\python\CHATec\docs\redes.pdf")

# Función para limpiar emojis de una cadena
def clean_emojis(text):
    emoji_pattern = re.compile(
        "["
        "\U0001F600-\U0001F64F"  # emoticons
        "\U0001F300-\U0001F5FF"  # symbols & pictographs
        "\U0001F680-\U0001F6FF"  # transport & map symbols
        "\U0001F1E0-\U0001F1FF"  # flags (iOS)
        "\U00002702-\U000027B0"
        "\U000024C2-\U0001F251"
        "]+", flags=re.UNICODE
    )
    return emoji_pattern.sub(r'', text).strip()

def initialize_system():
    """Inicialización completa del sistema con verificación paso a paso"""
    print("\n" + "="*50)
    print("Inicializando sistema...")
    
    # 1. Verificar PDF
    print("\n🔍 Verificando PDF...")
    if not PDF_PATH.exists():
        print(f"❌ Error: No se encontró el archivo en {PDF_PATH}")
        return None
    print(f"✅ PDF encontrado en: {PDF_PATH}")

    # 2. Cargar PDF
    try:
        print("\n📂 Cargando PDF...")
        loader = PyPDFLoader(str(PDF_PATH))
        pages = loader.load_and_split()
        print(f"✅ PDF cargado. Páginas: {len(pages)}")
    except Exception as e:
        print(f"❌ Error al cargar PDF: {str(e)}")
        return None

    # 3. Configurar embeddings
    try:
        print("\n🧠 Configurando modelo de embeddings...")
        embeddings = HuggingFaceEmbeddings(
            model_name="sentence-transformers/all-MiniLM-L6-v2",
            model_kwargs={'device': 'cpu'},
            encode_kwargs={
                'batch_size': 8
            }
        )
        # Test de embeddings
        test_embed = embeddings.embed_query("test")
        print(f"✅ Modelo listo. Vector de prueba: {len(test_embed)} dimensiones")
    except Exception as e:
        print(f"❌ Error en embeddings: {str(e)}")
        return None

    # 4. Procesar texto
    try:
        print("\n✂️ Procesando texto...")
        text_splitter = CharacterTextSplitter(
            chunk_size=800,
            chunk_overlap=100,
            separator="\n"
        )
        docs = text_splitter.split_documents(pages)
        print(f"✅ Texto procesado. Fragmentos: {len(docs)}")
    except Exception as e:
        print(f"❌ Error al procesar texto: {str(e)}")
        return None

    # 5. Crear base de conocimiento
    try:
        print("\n🛠️ Creando base de conocimiento...")
        db = FAISS.from_documents(docs, embeddings)
        print("🎉 ¡Sistema listo para recibir preguntas!")
        return db
    except Exception as e:
        print(f"❌ Error al crear base: {str(e)}")
        return None

# Inicialización del sistema
db = initialize_system()

@app.route('/')
def home():
    return render_template('index.html')

# Ruta para el mensaje de bienvenida
@app.route('/welcome_message', methods=['GET'])
def welcome_message():
    message = {
        "answer": "¡Hola! 👋 Soy tu asistente especializado en Redes de Computadoras. Puedes saludarme con 'Hola' o preguntarme directamente sobre temas de redes. ¿En qué puedo ayudarte hoy?",
        "page": "Inicio",
        "status": "success",
        "related_questions": [
            "¿Qué es una red LAN? 🏠",
            "¿Cómo funciona un router? 📶",
            "¿Qué es un ataque DDoS? ⚠️"
        ]
    }
    return jsonify(message)

@app.route('/ask', methods=['POST'])
def ask():
    try:
        if not db:
            return jsonify({
                "error": "Sistema no inicializado",
                "solution": "Verifique los logs del servidor"
            }), 500

        data = request.get_json()
        question = data.get('question', '').strip().lower()  # Convertir a minúsculas
        
        if not question:
            return jsonify({"error": "Pregunta vacía"}), 400

        # Manejo de saludos especiales
        greetings = {
            'hola': {
                "answer": "¡Hola! 😊 Soy tu asistente especializado en redes de computadoras. ¿En qué puedo ayudarte hoy?",
                "related": [
                    "¿Qué es una red de computadoras? 🌐",
                    "¿Qué es la seguridad informática? 🔒",
                    "¿Cuáles son los tipos de riesgos en redes? ⚠️"
                ]
            },
            'cómo estás': {
                "answer": "¡Estoy muy bien, gracias por preguntar! 💻 Listo para ayudarte con todo lo relacionado a redes. ¿Qué necesitas saber?",
                "related": [
                    "¿Qué es un firewall? 🔥",
                    "¿Qué es la criptografía? 🔑",
                    "¿Qué es una VPN? 🌐"
                ]
            },
            'buenos días': {
                "answer": "¡Buenos días! ☀️ ¿En qué puedo ayudarte con tus consultas sobre redes hoy?",
                "related": [
                    "¿Qué es el modelo TCP/IP? 📊",
                    "¿Cómo configurar una red segura? 🔐",
                    "¿Qué dispositivos necesita una red? 💻"
                ]
            },
            'buenas tardes': {
                "answer": "¡Buenas tardes! 🌇 ¿Qué tema de redes te interesa conocer hoy?",
                "related": [
                    "¿Qué es DNS? 🌍",
                    "¿Cómo funciona el protocolo HTTP? 🌐",
                    "¿Qué son los puertos lógicos? 🔌"
                ]
            },
            'buenas noches': {
                "answer": "¡Buenas noches! 🌙 Aunque sea tarde, estoy aquí para ayudarte con redes. ¿Cuál es tu consulta?",
                "related": [
                    "¿Qué es una red privada virtual? 🛡️",
                    "¿Cómo proteger una red doméstica? 🏠",
                    "¿Qué es el phishing? 🎣"
                ]
            }
        }

        # Verificar si la pregunta es un saludo conocido
        for greeting in greetings:
            if greeting in question:
                return jsonify({
                    "answer": greetings[greeting]["answer"],
                    "page": "Saludo",
                    "status": "success",
                    "related_questions": greetings[greeting]["related"]
                })

        # Si no es un saludo, procesar como pregunta normal
        cleaned_question = clean_emojis(question)
        print(f"\n📩 Pregunta (limpia): '{cleaned_question}' (Original: '{question}')")
        
        found_docs_with_scores = db.similarity_search_with_score(cleaned_question, k=5)
        
        RELEVANCE_THRESHOLD = 0.9

        doc_to_return = None
        related_questions_list = []

        if found_docs_with_scores:
            print(f"DEBUG: found_docs_with_scores tiene {len(found_docs_with_scores)} elementos.")
            for i, item in enumerate(found_docs_with_scores):
                if isinstance(item, tuple) and len(item) == 2:
                    doc, score = item
                    print(f"📊 Candidato {i+1}: '{doc.page_content[:50]}...' (Score: {score:.4f})")
                    if score < RELEVANCE_THRESHOLD:
                        doc_to_return = doc
                        break 
                else:
                    print(f"⚠️ DEBUG: Elemento inesperado en found_docs_with_scores[{i}]: {item}")

            if doc_to_return:
                remaining_docs = [
                    (d, s) for d, s in found_docs_with_scores 
                    if isinstance((d, s), tuple) and len((d, s)) == 2 and d != doc_to_return and s < RELEVANCE_THRESHOLD + 0.15
                ]

                question_lower = cleaned_question.lower()
                if "red" in question_lower or "redes" in question_lower:
                    related_questions_list.append("¿Cuáles son los componentes de una red? 🔌")
                    related_questions_list.append("¿Cómo funciona el modelo OSI? 📊")
                if "seguridad" in question_lower or "informática" in question_lower or "ciberseguridad" in question_lower:
                    related_questions_list.append("¿Qué tipos de ataques existen? 💣")
                    related_questions_list.append("¿Cómo se protege una red de amenazas? 🛡️")
                if "riesgos" in question_lower:
                    related_questions_list.append("¿Cómo se gestionan los riesgos en una red? ✅")
                    related_questions_list.append("¿Qué es la evaluación de riesgos? 📈")
                if "protocolo" in question_lower:
                    related_questions_list.append("¿Qué es el protocolo TCP/IP? 📡")
                    related_questions_list.append("¿Qué otros protocolos de red existen? ❓")
                if "vpn" in question_lower or "privada virtual" in question_lower:
                    related_questions_list.append("¿Para qué sirve una VPN? ❓")
                    related_questions_list.append("¿Es segura una VPN? 🔒")
                if "isbn" in question_lower or "libro" in question_lower or "autor" in question_lower:
                    related_questions_list.append("¿Quién es el autor? ✍️")
                    related_questions_list.append("¿Cuál es la editorial? 🏢")

                for r_doc_tuple in remaining_docs:
                    if len(related_questions_list) >= 5:
                        break
                    
                    r_doc, r_score = r_doc_tuple
                    content = r_doc.page_content
                    sentences = [s.strip() for s in content.split('.') if s.strip()]
                    for s in sentences:
                        if len(s) > 15 and len(s) < 80:
                            if "qué es" in s.lower() or "cómo funciona" in s.lower() or "tipos de" in s.lower() or "cuáles son" in s.lower():
                                related_questions_list.append(s.split(',')[0].strip() + "❓")
                                break
                            elif "riesgos" in s.lower() or "seguridad" in s.lower() or "protocolo" in s.lower():
                                related_questions_list.append(f"¿Qué hay sobre {s.split(',')[0].strip()}? 💡")
                                break
            
                if len(related_questions_list) < 2 and doc_to_return:
                    related_questions_list.append("¿Puedes darme más detalles sobre esto? 🧐")
                    related_questions_list.append("¿Qué otros conceptos relacionados existen? ➕")

        if doc_to_return is None:
            print("📤 No se encontraron resultados relevantes en el documento o la relevancia es baja.")
            return jsonify({
                "answer": "Lo siento, esa pregunta parece estar fuera del alcance de mi conocimiento sobre redes de computadoras. Solo puedo responder sobre el contenido del documento. ¿Quizás quieras preguntarme sobre...?",
                "page": "N/A",
                "status": "warning",
                "related_questions": [
                    "¿Qué es un firewall? 🔥",
                    "¿Qué es la criptografía? 🔑",
                    "¿Qué es una VPN? 🌐",
                    "¿Cuáles son los ataques más comunes? 🚨",
                    "¿Quién es el autor del libro? ✍️"
                ]
            }), 200
        
        answer = doc_to_return.page_content[:2000]
        print(f"📤 Respuesta encontrada (página {doc_to_return.metadata.get('page', 'N/A')})")
        
        return jsonify({
            "answer": answer,
            "page": doc_to_return.metadata.get('page', 'N/A'),
            "status": "success",
            "related_questions": list(set(related_questions_list))
        })

    except Exception as e:
        print(f"⚠️ Error en /ask: {str(e)}")
        return jsonify({
            "error": "Error al procesar la pregunta",
            "details": str(e),
            "related_questions": [
                "¿Qué es una red de computadoras? 🌐",
                "¿Qué es la seguridad informática? 🔒",
                "¿Cómo puedo proteger mi red? 🛡️"
            ]
        }), 500

if __name__ == '__main__':
    app.run(debug=True, port=5000)