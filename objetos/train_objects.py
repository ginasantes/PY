import tensorflow as tf
from tensorflow.keras.preprocessing.image import ImageDataGenerator
from tensorflow.keras.models import Sequential
from tensorflow.keras.layers import Conv2D, MaxPooling2D, Flatten, Dense
import os

# 1. Define las rutas a tus carpetas de datos (crea estas carpetas)
train_dir = 'C:\\Users\\SANTESOLARTEGEORGINA\\python\\objetos\\data\\train'
validation_dir = 'C:\\Users\\SANTESOLARTEGEORGINA\\python\\objetos\\data\\validation'

print(f"Ruta del directorio de entrenamiento: {train_dir}")
print(f"Ruta del directorio de validación: {validation_dir}")

# Asegúrate de que las carpetas existan (esto ya no es estrictamente necesario con rutas absolutas, pero déjalo por si acaso)
os.makedirs(train_dir, exist_ok=True)
os.makedirs(validation_dir, exist_ok=True)

# 2. Preprocesamiento de imágenes
image_size = (64, 64)
batch_size = 32

train_datagen = ImageDataGenerator(
    rescale=1./255,
    shear_range=0.2,
    zoom_range=0.2,
    horizontal_flip=True
)

validation_datagen = ImageDataGenerator(rescale=1./255)

train_generator = train_datagen.flow_from_directory(
    train_dir,
    target_size=image_size,
    batch_size=batch_size,
    class_mode='categorical'  # Para 5 clases
)

print("Clases encontradas en el generador de entrenamiento:", train_generator.class_indices)
print("Número de imágenes en el generador de entrenamiento:", train_generator.samples)

validation_generator = validation_datagen.flow_from_directory(
    validation_dir,
    target_size=image_size,
    batch_size=batch_size,
    class_mode='categorical'  # Para 5 clases
)

print("Clases encontradas en el generador de validación:", validation_generator.class_indices)
print("Número de imágenes en el generador de validación:", validation_generator.samples)

# 3. Define la arquitectura del modelo
model = Sequential([
    Conv2D(32, (3, 3), activation='relu', input_shape=(image_size[0], image_size[1], 3)),
    MaxPooling2D((2, 2)),
    Conv2D(64, (3, 3), activation='relu'),
    MaxPooling2D((2, 2)),
    Flatten(),
    Dense(128, activation='relu'),
    Dense(5, activation='softmax')  # 5 neuronas de salida (una por clase) con softmax
])

# 4. Compila el modelo
model.compile(optimizer='adam',
              loss='categorical_crossentropy',
              metrics=['accuracy'])

# 5. Entrena el modelo
epochs = 10  # Puedes aumentar esto con más datos

history = model.fit(
    train_generator,
    steps_per_epoch=train_generator.samples // batch_size,
    epochs=epochs,
    validation_data=validation_generator,
    validation_steps=validation_generator.samples // batch_size
)

# 6. Guarda el modelo entrenado
model.save('objects_classifier.h5')
print("Modelo entrenado y guardado como objects_classifier.h5")

# Opcional: Visualizar el entrenamiento
import matplotlib.pyplot as plt

acc = history.history['accuracy']
val_acc = history.history['val_accuracy']
loss = history.history['loss']
val_loss = history.history['val_loss']

epochs_range = range(epochs)

plt.figure(figsize=(12, 4))
plt.subplot(1, 2, 1)
plt.plot(epochs_range, acc, label='Training Accuracy')
plt.plot(epochs_range, val_acc, label='Validation Accuracy')
plt.legend(loc='lower right')
plt.title('Training and Validation Accuracy')

plt.subplot(1, 2, 2)
plt.plot(epochs_range, loss, label='Training Loss')
plt.plot(epochs_range, val_loss, label='Validation Loss')
plt.legend(loc='upper right')
plt.title('Training and Validation Loss')
plt.show()