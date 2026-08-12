import cv2
import numpy as np
from tensorflow.keras.models import load_model

# Cargar el modelo entrenado
model = load_model('objects_classifier.h5')
image_size = (64, 64)
class_names = ['espejo', 'goma', 'llavero', 'memoriaUSB', 'zacapuntas']  # Ajusta el orden según tu entrenamiento

def preprocess_frame(frame):
    resized_frame = cv2.resize(frame, image_size)
    normalized_frame = resized_frame / 255.0
    expanded_frame = np.expand_dims(normalized_frame, axis=0)
    return expanded_frame

def main():
    camera = cv2.VideoCapture(0)  # 0 indica la cámara predeterminada

    if not camera.isOpened():
        print("No se pudo abrir la cámara.")
        return

    while True:
        success, frame = camera.read()
        if not success:
            print("Error al leer el fotograma de la cámara.")
            break

        processed_frame = preprocess_frame(frame)
        prediction = model.predict(processed_frame)
        predicted_class_index = np.argmax(prediction)
        confidence = prediction[0][predicted_class_index]
        predicted_class_name = class_names[predicted_class_index]

        label = f"{predicted_class_name}: {confidence:.2f}"
        cv2.putText(frame, label, (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.7, (0, 255, 0), 2)

        cv2.imshow("Detección de Objetos en Tiempo Real", frame)

        if cv2.waitKey(1) & 0xFF == ord('q'):
            break

    camera.release()
    cv2.destroyAllWindows()

if __name__ == "__main__":
    main()