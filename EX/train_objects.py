import tensorflow as tf
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Conv2D, MaxPooling2D, Flatten, Dense, Dropout
from tensorflow.keras.preprocessing.image import ImageDataGenerator
import os

# --- Configuración de rutas y parámetros ---
# Ruta base donde se encuentran tus carpetas 'train' y 'validation'
# Esto es 'c:/Users/SANTESOLARTEGEORGINA/python/EX/data/' según tus capturas
DATA_DIR = 'c:/Users/SANTESOLARTEGEORGINA/python/EX/data' # <--- CAMBIA ESTO A LA RUTA ABSOLUTA

# Ruta donde se guardará el modelo entrenado
MODEL_SAVE_DIR = 'c:/Users/SANTESOLARTEGEORGINA/python/EX/models' # <--- CAMBIA ESTO TAMBIÉN A LA RUTA ABSOLUTA
MODEL_FILENAME = 'alphabet_classifier.h5'

IMAGE_SIZE = (64, 64) # Debe coincidir con el tamaño de entrada de tu modelo
BATCH_SIZE = 32
EPOCHS = 15 # Puedes ajustar esto. Más épocas pueden mejorar el rendimiento, pero también llevar a sobreajuste.

# Asegúrate de que la carpeta donde guardarás el modelo exista
os.makedirs(MODEL_SAVE_DIR, exist_ok=True)

# --- 1. Preparación de los datos con ImageDataGenerator ---
# ImageDataGenerator es una herramienta poderosa para cargar y aumentar datos
# para el entrenamiento de modelos de Keras.
train_datagen = ImageDataGenerator(
    rescale=1./255,          # Normaliza los píxeles a un rango de 0-1
    rotation_range=10,       # Rota ligeramente las imágenes
    width_shift_range=0.1,   # Desplaza las imágenes horizontalmente
    height_shift_range=0.1,  # Desplaza las imágenes verticalmente
    shear_range=0.1,         # Aplicar corte
    zoom_range=0.1,          # Aplicar zoom
    horizontal_flip=False,   # No voltear horizontalmente para letras, ya que cambiaría su significado
    fill_mode='nearest'      # Rellena píxeles recién creados con el píxel más cercano
)

validation_datagen = ImageDataGenerator(rescale=1./255) # Solo escalado para validación

# Carga los datos de entrenamiento
train_generator = train_datagen.flow_from_directory(
    os.path.join(DATA_DIR, 'train'),
    target_size=IMAGE_SIZE,
    batch_size=BATCH_SIZE,
    color_mode='grayscale', # Si tus imágenes son en blanco y negro (letras)
    class_mode='categorical' # Para clasificación multi-clase (A, B, C...)
)

# Carga los datos de validación
validation_generator = validation_datagen.flow_from_directory(
    os.path.join(DATA_DIR, 'validation'),
    target_size=IMAGE_SIZE,
    batch_size=BATCH_SIZE,
    color_mode='grayscale',
    class_mode='categorical'
)

# Obtén el número de clases (letras del alfabeto)
num_classes = len(train_generator.class_indices)
print(f"Número de clases detectadas: {num_classes}")

# --- 2. Construcción del Modelo de Red Neuronal Convolucional (CNN) ---
model = Sequential([
    # Primera capa convolucional y de pooling
    Conv2D(32, (3, 3), activation='relu', input_shape=(IMAGE_SIZE[0], IMAGE_SIZE[1], 1)),
    MaxPooling2D((2, 2)),
    
    # Segunda capa convolucional y de pooling
    Conv2D(64, (3, 3), activation='relu'),
    MaxPooling2D((2, 2)),
    
    # Tercera capa convolucional y de pooling (opcional, para modelos más profundos)
    Conv2D(128, (3, 3), activation='relu'),
    MaxPooling2D((2, 2)),
    
    # Aplanar las capas para alimentar la red densa
    Flatten(),
    
    # Capas densas (fully connected)
    Dense(128, activation='relu'),
    Dropout(0.5), # Regularización para evitar sobreajuste
    Dense(num_classes, activation='softmax') # Capa de salida con activación softmax para clasificación
])

# --- 3. Compilación del Modelo ---
model.compile(optimizer='adam',
              loss='categorical_crossentropy',
              metrics=['accuracy'])

model.summary() # Muestra un resumen de la arquitectura del modelo

# --- 4. Entrenamiento del Modelo ---
print("\nIniciando el entrenamiento del modelo...")
history = model.fit(
    train_generator,
    epochs=EPOCHS,
    validation_data=validation_generator,
    steps_per_epoch=train_generator.samples // BATCH_SIZE, # Número de lotes por época
    validation_steps=validation_generator.samples // BATCH_SIZE # Número de lotes de validación por época
)
print("Entrenamiento completado.")

# --- 5. Guardar el Modelo Entrenado ---
model_save_path = os.path.join(MODEL_SAVE_DIR, MODEL_FILENAME)
model.save(model_save_path)
print(f"Modelo guardado exitosamente en: {os.path.abspath(model_save_path)}")

# Puedes añadir código aquí para graficar el historial de entrenamiento
# (accuracy y loss) si lo deseas, usando 'history'
