from flask import Flask, render_template, request
from tensorflow.keras.models import load_model
from tensorflow.keras.preprocessing import image
import numpy as np
import os


app = Flask(__name__)
model = load_model(r'C:\Users\SANTESOLARTEGEORGINA\python\cat_dog_app\cat_dog_classifier.h5')

def predict_image(img_path):
    img = image.load_img(img_path, target_size=(64, 64))
    img_array = image.img_to_array(img)
    img_array = np.expand_dims(img_array, axis=0)
    prediction = model.predict(img_array)
    return 'dog' if prediction[0][0] > 0.5 else 'cat'

@app.route('/', methods=['GET', 'POST'])
def index():
    if request.method == 'POST':
        if 'image' not in request.files:
            return "Error: No se envió ninguna imagen", 400
        img_file = request.files['image']
        if img_file.filename == '':
            return "Error: No se seleccionó ningún archivo", 400

        # Crear la carpeta 'static' si no existe
        static_folder = 'static'
        if not os.path.exists(static_folder):
            os.makedirs(static_folder)

        img_path = os.path.join(static_folder, img_file.filename)
        img_file.save(img_path)

        # Pasamos la ruta relativa de la imagen a la plantilla
        img_url = img_file.filename

        prediction = predict_image(img_path)
        return render_template('index.html', prediction=prediction, img_url=img_url)

    return render_template('index.html')

if __name__ == '__main__':
    app.run(debug=True)
