import cv2

# Intenta abrir la cámara predeterminada (índice 0).
# Si tienes múltiples cámaras, puedes intentar con índices 1, 2, etc.
cap = cv2.VideoCapture(0)

# Verifica si la cámara se abrió correctamente
if not cap.isOpened():
    print("No se pudo abrir la cámara.")
    exit()

while True:
    # Captura un fotograma desde la cámara
    ret, frame = cap.read()

    # 'ret' es un valor booleano que indica si la lectura fue exitosa.
    # 'frame' es la imagen capturada como un array NumPy.

    if not ret:
        print("No se pudo recibir el fotograma (¿fin del stream?). Saliendo ...")
        break

    # Muestra el fotograma capturado en una ventana llamada "Cámara"
    cv2.imshow("Cámara", frame)

    # Espera 1 milisegundo por una pulsación de tecla.
    # Si se presiona la tecla 'q', sale del bucle.
    if cv2.waitKey(1) & 0xFF == ord('q'):
        break

# Cuando todo esté hecho, libera la captura y destruye las ventanas.
cap.release()
cv2.destroyAllWindows()