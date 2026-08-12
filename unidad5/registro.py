from flask import Flask, request, render_template, redirect, url_for, session, flash, g
import sqlite3
import os
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename
from datetime import datetime

app = Flask(__name__)
app.secret_key = 'tu_clave_secreta'  # ¡Cambia esto por una cadena segura!
DATABASE = 'usuarios.db'
UPLOAD_FOLDER = 'static/profile_pics'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'gif'}

app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

def allowed_file(filename):
    """
    Verifica si el archivo tiene una extensión permitida.
    Args:
        filename (str): El nombre del archivo a verificar.
    Returns:
        bool: True si la extensión es permitida, False de lo contrario.
    """
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS

def get_db():
    """
    Establece una conexión a la base de datos.
    Returns:
        sqlite3.Connection: Un objeto de conexión a la base de datos.
    """
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DATABASE)
        db.row_factory = sqlite3.Row  # Esto es importante para acceder a los resultados como diccionarios
    return db

@app.teardown_appcontext
def close_db(exception):
    """
    Cierra la conexión a la base de datos al finalizar el contexto de la aplicación.
    """
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def init_db():
    """
    Inicializa la base de datos creando las tablas a partir del esquema.sql.
    """
    with app.app_context():
        db = get_db()
        with app.open_resource('schema.sql', mode='r') as f:
            db.cursor().executescript(f.read())
        db.commit()
        
@app.cli.command('initdb') # Agregado para poder inicializar la BD desde la línea de comandos
def initdb_command():
    """Inicializa la base de datos."""
    init_db()
    print('Base de datos inicializada.')

@app.route('/')
def inicio():
    """
    Ruta para la página de inicio.
    Returns:
        str: El HTML renderizado de la página de inicio.
    """
    return render_template('inicio.html')

@app.route('/registro', methods=['GET', 'POST'])
def registro():
    """
    Ruta para el registro de nuevos usuarios.
    Si el método es GET, muestra el formulario de registro.
    Si el método es POST, procesa los datos del formulario, valida la información,
    crea el usuario en la base de datos y lo redirige al inicio de sesión.
    Returns:
        str: El HTML renderizado del formulario de registro o la redirección al inicio de sesión.
    """
    error = None
    if request.method == 'POST':
        nombre = request.form['nombre']
        email = request.form['email']
        usuario = request.form['usuario']
        contrasena = request.form['contrasena']
        confirmar_contrasena = request.form['confirmar_contrasena']

        if not nombre or not email or not usuario or not contrasena or contrasena != confirmar_contrasena:
            error = 'Todos los campos son requeridos y las contraseñas deben coincidir.'
        else:
            conn = get_db()
            cursor = conn.cursor()
            if cursor.execute('SELECT id FROM usuarios WHERE usuario = ?', (usuario,)).fetchone() is not None:
                error = f'El usuario {usuario} ya está registrado.'

        if error is None:
            contrasena_hash = generate_password_hash(contrasena)
            try: #agrego try catch
                conn = get_db()
                cursor = conn.cursor()
                cursor.execute(
                    'INSERT INTO usuarios (nombre, email, usuario, contrasena) VALUES (?, ?, ?, ?)',
                    (nombre, email, usuario, contrasena_hash)
                )
                conn.commit()
                usuario_id = cursor.lastrowid

                cursor.execute(
                    'INSERT INTO perfiles (usuario_id, nombre, foto) VALUES (?, ?, ?)',
                    (usuario_id, nombre, 'default_profile.png')
                )
                conn.commit()
                flash('Registro exitoso. Por favor, inicia sesión.', 'success')
                return redirect(url_for('login'))
            except sqlite3.Error as e: #capturo el error
                conn.rollback()
                flash(f'Error en la base de datos: {e}', 'error')
                
        flash(error)
    return render_template('registro.html', error=error)

@app.route('/login', methods=['GET', 'POST'])
def login():
    """
    Ruta para el inicio de sesión de usuarios.
    Si el método es POST, procesa los datos del formulario, verifica las credenciales
    y, si son correctas, inicia la sesión del usuario y lo redirige a la selección de perfil.
    Returns:
        str: El HTML renderizado del formulario de inicio de sesión o la redirección al inicio de sesión.
    """
    error = None # Inicializa la variable error
    if request.method == 'POST':
        usuario = request.form['usuario']
        contrasena = request.form['contrasena']
        conn = get_db()
        cursor = conn.cursor()
        user = cursor.execute('SELECT id, contrasena FROM usuarios WHERE usuario = ?', (usuario,)).fetchone()

        if user is not None and check_password_hash(user[1], contrasena):
            session['user_id'] = user[0]
            return redirect(url_for('seleccionar_perfil'))
        else:
            error = 'Usuario o contraseña incorrectos.' # Asigna el mensaje de error
        flash(error) # Muestra el mensaje de error
    return render_template('login.html', error=error) # Pasa la variable error al template

@app.route('/logout')
def logout():
    """
    Ruta para el cierre de sesión de usuarios.
    Elimina la información del usuario y del perfil de la sesión y redirige al inicio.
    Returns:
        str: La redirección a la página de inicio.
    """
    session.pop('user_id', None)
    session.pop('perfil_activo', None)
    return redirect(url_for('inicio'))

@app.route('/seleccionar_perfil')
def seleccionar_perfil():
    """
    Ruta para la selección de perfil de usuario.
    Si el usuario ha iniciado sesión, obtiene los perfiles asociados a su cuenta.
    Si no hay perfiles, crea uno por defecto.  Luego, muestra la página para que el usuario
    elija un perfil.
    Returns:
        str: El HTML renderizado de la página de selección de perfil o la redirección al inicio.
    """
    if 'user_id' in session:
        conn = get_db()
        cursor = conn.cursor()
        perfiles = cursor.execute(
            'SELECT id, nombre, foto FROM perfiles WHERE usuario_id = ?', (session['user_id'],)
        ).fetchall()
        if not perfiles:
            try:
                usuario_id = session['user_id']
                nombre_usuario = cursor.execute('SELECT nombre FROM usuarios WHERE id = ?', (usuario_id,)).fetchone()[0]
                cursor.execute(
                    'INSERT INTO perfiles (usuario_id, nombre, foto) VALUES (?, ?, ?)',
                    (usuario_id, nombre_usuario, 'default_profile.png')
                )
                conn.commit()
                perfiles = cursor.execute(
                    'SELECT id, nombre, foto FROM perfiles WHERE usuario_id = ?', (session['user_id'],)
                ).fetchall()
            except sqlite3.Error as e:
                conn.rollback()
                flash(f'Error al crear perfil por defecto: {e}', 'error')
                return redirect(url_for('seleccionar_perfil'))  # o render_template con mensaje de error
        return render_template('seleccionar_perfil.html', perfiles=perfiles)
    return redirect(url_for('inicio'))

@app.route('/seleccionar_perfil/<int:perfil_id>')
def perfil_seleccionado(perfil_id):
    """
    Ruta para establecer el perfil activo del usuario.
    Verifica que el perfil pertenezca al usuario y, si es así, lo establece como activo
    en la sesión y redirige a la página de películas.
    Args:
        perfil_id (int): El ID del perfil seleccionado.
    Returns:
        str: La redirección a la página de películas o a la selección de perfil si hay un error.
    """
    if 'user_id' in session:
        conn = get_db()
        cursor = conn.cursor()
        perfil = cursor.execute('SELECT id FROM perfiles WHERE id = ? AND usuario_id = ?', (perfil_id, session['user_id'])).fetchone()
        if perfil:
            session['perfil_activo'] = perfil_id
            return redirect(url_for('peliculas'))
        else:
            flash('Perfil no encontrado o no pertenece al usuario.', 'error')
            return redirect(url_for('seleccionar_perfil'))
    return redirect(url_for('login'))

@app.route('/peliculas')
def peliculas():
    """
    Ruta para la página de películas.
    Si el usuario ha iniciado sesión y ha seleccionado un perfil, muestra la lista de películas.
    Returns:
        str: El HTML renderizado de la página de películas o la redirección a la selección de perfil.
    """
    if 'user_id' in session and 'perfil_activo' in session:
        conn = get_db()
        cursor = conn.cursor()
        cursor.execute('SELECT id, titulo, genero FROM peliculas')  # Obtener todas las películas con género.  Añadí titulo
        peliculas = cursor.fetchall()
        return render_template('pelicula.html', peliculas=peliculas)
    return redirect(url_for('seleccionar_perfil'))

@app.route('/ver_pelicula/<int:pelicula_id>')
def ver_pelicula(pelicula_id):
    """
    Ruta para registrar la visualización de una película por un perfil.
    Verifica que el usuario y el perfil estén activos en la sesión y que la película exista.
    Registra la visualización en el historial y redirige a la página de películas.
    Args:
        pelicula_id (int): El ID de la película que se ha visto.
    Returns:
        str: La redirección a la página de películas o a la página de inicio de sesión si hay un error.
    """
    if 'user_id' in session and 'perfil_activo' in session:
        conn = get_db()
        cursor = conn.cursor()
        pelicula = cursor.execute('SELECT id FROM peliculas WHERE id = ?', (pelicula_id,)).fetchone()
        if not pelicula:
            flash('Película no encontrada.', 'error')
            return redirect(url_for('peliculas'))
        try: #agrego try catch
            cursor.execute(
                'INSERT INTO historial_visualizacion (perfil_id, pelicula_id) VALUES (?, ?)',
                (session['perfil_activo'], pelicula_id)
            )
            conn.commit()
            flash('Película agregada al historial de visualización.', 'success')
            return redirect(url_for('peliculas'))
        except sqlite3.Error as e: #capturo error
            conn.rollback()
            flash(f'Error al agregar película al historial: {e}', 'error')
            return redirect(url_for('peliculas'))
    return redirect(url_for('login'))

@app.route('/recomendaciones')
def recomendaciones():
    """
    Ruta para mostrar las recomendaciones de películas al usuario, basadas en su historial de visualización.
    """
    if 'user_id' in session and 'perfil_activo' in session:
        conn = get_db()
        cursor = conn.cursor()

        # Obtener el historial de visualización del usuario actual
        historial = cursor.execute(
            """
            SELECT p.genero, p.id, p.titulo
            FROM historial_visualizacion h
            JOIN peliculas p ON h.pelicula_id = p.id
            WHERE h.perfil_id = ?
            """,
            (session['perfil_activo'],)
        ).fetchall()

        # Extraer los géneros de las películas vistas
        generos_vistos = [fila['genero'] for fila in historial]
        peliculas_vistas_ids = [fila['id'] for fila in historial]
        peliculas_vistas_titulos = [fila['titulo'] for fila in historial]  # Para Debug

        print(f"Historial de películas vistas (perfil {session['perfil_activo']}): {peliculas_vistas_titulos} con géneros: {generos_vistos}")  # Debug

        # Contar la frecuencia de cada género
        conteo_generos = {}
        for genero in generos_vistos:
            if genero in conteo_generos:
                conteo_generos[genero] += 1
            else:
                conteo_generos[genero] = 1

        print(f"Conteo de géneros: {conteo_generos}")  # Debug

        # Determinar el género preferido (el más visto)
        genero_preferido = max(conteo_generos, key=conteo_generos.get) if conteo_generos else None

        print(f"Género preferido: {genero_preferido}")  # Debug

        if genero_preferido:
            # Obtener películas del género preferido que NO estén en el historial del usuario
            peliculas_recomendadas = cursor.execute(
                """
                SELECT p.id, p.titulo, p.genero
                FROM peliculas p
                WHERE p.genero = ?
                AND p.id NOT IN (SELECT pelicula_id FROM historial_visualizacion WHERE perfil_id = ?)
                """,
                (genero_preferido, session['perfil_activo'])
            ).fetchall()
            print(f"Películas recomendadas del género '{genero_preferido}': {peliculas_recomendadas}")  # Debug
        else:
            peliculas_recomendadas = []
            print("No se encontraron géneros en el historial del usuario.")  # Debug

        return render_template('recomendaciones.html', peliculas_recomendadas=peliculas_recomendadas)
    return redirect(url_for('login'))

@app.route('/agregar_perfil', methods=['GET', 'POST'])
def agregar_perfil():
    """
    Ruta para agregar un nuevo perfil a la cuenta del usuario.
    Si el método es POST, procesa los datos del formulario, incluyendo el nombre y la foto del perfil,
    y crea el nuevo perfil en la base de datos.
    Returns:
        str: El HTML renderizado del formulario para agregar perfil o la redirección a la selección de perfil.
    """
    if 'user_id' in session:
        if request.method == 'POST':
            nombre_perfil = request.form['nombre_perfil']
            foto_perfil = request.files['foto_perfil']

            if not nombre_perfil:
                flash('El nombre del perfil es requerido.', 'error')
                return render_template('agregar_perfil.html')

            filename = 'default_profile.png'
            if foto_perfil and allowed_file(foto_perfil.filename):
                filename = secure_filename(foto_perfil.filename)
                foto_perfil.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
            try: #agrego try catch
                conn = get_db()
                cursor = conn.cursor()
                cursor.execute(
                    'INSERT INTO perfiles (usuario_id, nombre, foto) VALUES (?, ?, ?)',
                    (session['user_id'], nombre_perfil, filename)
                )
                conn.commit()
                conn.close()
                flash('Perfil agregado exitosamente.', 'success')
                return redirect(url_for('seleccionar_perfil'))
            except sqlite3.Error as e: #capturo error
                conn.rollback()
                flash(f'Error al agregar perfil: {e}', 'error')
                return render_template('agregar_perfil.html') #renderizo el template y muestro el error
        return render_template('agregar_perfil.html')
    return redirect(url_for('login'))

@app.route('/editar_perfiles', methods=['GET', 'POST'])
def editar_perfiles():
    """
    Ruta para editar los perfiles de un usuario.
    Si el método es GET, obtiene los perfiles del usuario y los muestra en un formulario de edición.
    Si el método es POST, procesa los datos del formulario para actualizar los nombres y las fotos de los perfiles.
    Returns:
        str: El HTML renderizado del formulario de edición de perfiles o la redirección a la selección de perfil.
    """
    if 'user_id' in session:
        conn = get_db()
        cursor = conn.cursor()
        usuario_id = session['user_id']

        perfiles = cursor.execute(
            'SELECT id, nombre, foto FROM perfiles WHERE usuario_id = ?', (usuario_id,)
        ).fetchall()

        if request.method == 'POST':
            try: #agrego try catch
                for perfil in perfiles:
                    perfil_id = perfil['id']
                    nuevo_nombre = request.form.get(f'nombre{perfil_id}')
                    nueva_foto = request.files.get(f'foto{perfil_id}')

                    if nuevo_nombre:
                        cursor = conn.cursor()
                        cursor.execute(
                            'UPDATE perfiles SET nombre = ? WHERE id = ?',
                            (nuevo_nombre, perfil_id)
                        )
                        conn.commit()
                    if nueva_foto and allowed_file(nueva_foto.filename):
                        filename = secure_filename(nueva_foto.filename)
                        nueva_foto.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))
                        cursor = conn.cursor()
                        cursor.execute(
                            'UPDATE perfiles SET foto = ? WHERE id = ?',
                            (filename, perfil_id)
                        )
                        conn.commit()
                flash('Perfiles actualizados exitosamente.', 'success')
                return redirect(url_for('seleccionar_perfil'))
            except sqlite3.Error as e: #capturo error
                conn.rollback()
                flash(f'Error al editar perfiles: {e}', 'error')
                return redirect(url_for('editar_perfiles')) # Mostrar de nuevo el formulario de edición con el error
            

        return render_template('editar_perfiles.html', perfiles=perfiles)
    return redirect(url_for('login'))

@app.route('/eliminar_perfil/<int:perfil_id>')
def eliminar_perfil(perfil_id):
    """
    Ruta para eliminar un perfil y sus subperfiles (si los hay).
    Args:
        perfil_id (int): El ID del perfil a eliminar.
    Returns:
        str: Redirige a la página de selección de perfiles.
    """
    if 'user_id' in session:
        conn = get_db()
        cursor = conn.cursor()
        try:
            perfil = cursor.execute('SELECT * FROM perfiles WHERE id = ? AND usuario_id = ?', (perfil_id, session['user_id'])).fetchone()
            if perfil:
                # Primero, obtener la foto del perfil que se va a eliminar
                foto_a_eliminar = perfil['foto']
                
                # Luego, eliminar los subperfiles asociados (si los hay)
                cursor.execute('DELETE FROM perfiles WHERE usuario_id = ? AND id != ?', (session['user_id'], perfil_id))
                
                # Luego, eliminar el perfil principal
                cursor.execute('DELETE FROM perfiles WHERE id = ?', (perfil_id,))
                conn.commit()
                
                # Eliminar el archivo de la foto si no es la foto por defecto
                if foto_a_eliminar != 'default_profile.png':
                    try:
                        os.remove(os.path.join(app.config['UPLOAD_FOLDER'], foto_a_eliminar))
                    except OSError as e:
                        print(f"Error al eliminar la foto del perfil: {e}")  # No interrumpir el proceso por esto
                
                flash('Perfil eliminado correctamente.', 'success')
            else:
                flash('Perfil no encontrado o no pertenece al usuario.', 'error')
        except sqlite3.Error as e:
            conn.rollback()
            flash(f'Error al eliminar perfil: {e}', 'error')
        finally:
            conn.close()
        return redirect(url_for('seleccionar_perfil'))
    return redirect(url_for('login'))
  
@app.route('/eliminar_perfiles')
def mostrar_eliminar_perfiles():
    """
    Ruta para mostrar la página de eliminación de perfiles.
    Obtiene la lista de perfiles del usuario actual para mostrarlos en la página.
    Returns:
        str: El HTML renderizado de la página eliminar_perfiles.html
    """
    if 'user_id' in session:
        conn = get_db()
        cursor = conn.cursor()
        perfiles = cursor.execute(
            'SELECT id, nombre, foto FROM perfiles WHERE usuario_id = ?', (session['user_id'],)
        ).fetchall()
        conn.close()
        return render_template('eliminar_perfiles.html', perfiles=perfiles)
    return redirect(url_for('login'))


if __name__ == '__main__':
    if not os.path.exists(UPLOAD_FOLDER):
        os.makedirs(UPLOAD_FOLDER)
    # No es necesario llamar a init_db() aquí.  Se llama en cada inicio de la aplicación.
    app.run(debug=True, use_reloader=False)
