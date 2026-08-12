import cv2
import numpy as np
from tensorflow.keras.models import load_model
import os

# --- Configuración de rutas y parámetros ---
# Ruta relativa del modelo. Asume que el modelo 'alphabet_classifier.h5'
# se encuentra dentro de la carpeta 'models', la cual está en el mismo directorio
# que este script.
MODEL_PATH = 'models/alphabet_classifier.h5' 

# Tamaño de imagen con el que se entrenó el modelo. ¡CRUCIAL que coincida!
IMAGE_SIZE = (64, 64) 

# Nombres de las clases (letras). Este orden DEBE ser el mismo que el orden
# alfabético en que tus subcarpetas de entrenamiento fueron procesadas por
# ImageDataGenerator. Si tu entrenamiento fue para 24 clases (ej. A-T, W-Z),
# esta lista debe reflejar ESE orden exacto.
class_names = [
    'A', 'B', 'C', 'D', 'E', 'F', 'G', 'H', 'I', 'J', 'K', 'L', 'M',
    'N', 'O', 'P', 'Q', 'R', 'S', 'T', 'W', 'X', 'Y', 'Z' 
]
# Si tu dataset tuviera las 26 letras de A-Z (mayúsculas), usarías:
# class_names = [chr(i) for i in range(65, 91)]


# --- Carga del Modelo Entrenado ---
try:
    current_script_dir = os.path.dirname(os.path.abspath(__file__))
    full_model_path = os.path.join(current_script_dir, MODEL_PATH)

    if not os.path.exists(full_model_path):
        raise FileNotFoundError(f"¡Error! No se encontró el archivo del modelo en la ruta esperada: {full_model_path}")
    
    print(f"Cargando modelo desde: {full_model_path}...")
    model = load_model(full_model_path)
    print("Modelo cargado correctamente.")

except Exception as e:
    print(f"Error crítico al cargar el modelo: {str(e)}")
    print("\n--- Soluciones para el error de carga del modelo ---")
    print("1. **Verifica la ruta y el nombre:**")
    print(f"   Asegúrate de que el archivo '{os.path.basename(MODEL_PATH)}' esté dentro de la carpeta 'models'.")
    print(f"   Y que la carpeta 'models' esté en '{current_script_dir}'.")
    print("2. **Entrena el modelo si aún no lo has hecho:**")
    print("   El archivo 'alphabet_classifier.h5' es el resultado de un entrenamiento.")
    print("   Si no existe, necesitas ejecutar el script de entrenamiento primero para crearlo.")
    print("3. **Ruta incorrecta:**")
    print("   Si entrenaste el modelo y lo guardaste en otro lugar o con otro nombre,")
    print("   actualiza la variable 'MODEL_PATH' en este script con la ruta y nombre correctos.")
    exit()

# --- Funciones de Preprocesamiento de Fotogramas ---

def preprocess_frame(frame, debug=False):
    """
    Preprocesa un solo fotograma de la cámara para la inferencia del modelo.
    Realiza conversión a escala de grises, redimensionamiento y normalización.
    Si debug es True, también muestra la imagen preprocesada.
    """
    if len(frame.shape) == 3 and frame.shape[2] == 3:
        frame_gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
    else:
        frame_gray = frame

    resized_frame = cv2.resize(frame_gray, IMAGE_SIZE, interpolation=cv2.INTER_AREA) # Usar INTER_AREA para reducir

    if len(resized_frame.shape) == 2:
        expanded_channel_frame = np.expand_dims(resized_frame, axis=-1)
    else:
        expanded_channel_frame = resized_frame

    normalized_frame = expanded_channel_frame / 255.0
    
    final_processed_frame = np.expand_dims(normalized_frame, axis=0) 

    # --- DEBUGGING VISUAL ---
    if debug:
        # Re-escala la imagen de 0-1 a 0-255 y la convierte a 8-bit para mostrar
        debug_img = (normalized_frame * 255).astype(np.uint8)
        # Ajusta el tamaño para que sea visible (ej. 200x200)
        debug_img_display = cv2.resize(debug_img, (200, 200), interpolation=cv2.INTER_NEAREST)
        cv2.imshow('Imagen Preprocesada (Modelo ve esto)', debug_img_display)
    # --- FIN DEBUGGING ---

    return final_processed_frame

# --- Función para Mostrar Predicciones en Pantalla ---

def display_predictions(frame, predictions):
    """
    Superpone las top K predicciones del modelo en el fotograma de la cámara.
    """
    top_k = 3 
    top_indices = np.argsort(predictions)[-top_k:][::-1]
    
    y_pos = 40 

    for i, idx in enumerate(top_indices):
        letter = class_names[idx] 
        confidence = predictions[idx] 

        if confidence > 0.85: 
            color = (0, 255, 0)  # Verde
        elif confidence > 0.6: 
            color = (0, 255, 255) # Amarillo
        else: 
            color = (0, 165, 255) # Naranja (BGR)
        
        text = f"{i+1}. {letter}: {confidence*100:.1f}%" 
        
        cv2.putText(frame, text, (20, y_pos), 
                    cv2.FONT_HERSHEY_SIMPLEX, 0.9, color, 2)
        y_pos += 40 
    
    return frame

# --- Función Principal de Reconocimiento en Tiempo Real ---

def run_camera_recognition():
    """
    Inicializa la cámara, captura fotogramas continuamente, los procesa,
    realiza predicciones con el modelo y muestra los resultados.
    """
    cap = cv2.VideoCapture(0) 
    
    if not cap.isOpened():
        print("¡Error! No se pudo abrir la cámara.")
        print("Asegúrate de que la cámara esté conectada, encendida y no esté siendo usada por otra aplicación.")
        return 
    
    print("Cámara activada. Muestra una letra MAYÚSCULA clara frente a ella.")
    print("Presiona la tecla 'q' para salir en cualquier momento.")
    # Ventana de depuración (opcional, actívala para ver qué ve el modelo)
    # cv2.namedWindow('Imagen Preprocesada (Modelo ve esto)', cv2.WINDOW_NORMAL)

    while True:
        ret, frame = cap.read() 
        
        if not ret:
            print("¡Error! No se pudo capturar un fotograma de la cámara. Reintentando...")
            continue 
        
        frame = cv2.flip(frame, 1) # Voltea el fotograma (modo "espejo")
        
        # Preprocesa el fotograma. Aquí activamos el modo de depuración para ver la imagen.
        # ¡IMPORTANTE!: Comenta `debug=True` o cámbialo a `debug=False` una vez que termines de depurar.
        processed_frame = preprocess_frame(frame, debug=True) 
        
        predictions = model.predict(processed_frame, verbose=0)[0] 
        
        frame_with_predictions = display_predictions(frame.copy(), predictions)
        
        cv2.putText(frame_with_predictions, "Muestra una letra MAYUSCULA a la camara", 
                    (20, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
        
        cv2.imshow('Reconocimiento de Letras Mayusculas en Tiempo Real', frame_with_predictions)
        
        if cv2.waitKey(1) & 0xFF == ord('q'):
            break
    
    cap.release() 
    cv2.destroyAllWindows() 
    print("Cámara liberada y ventanas de visualización cerradas.")

if __name__ == "__main__":
    run_camera_recognition()