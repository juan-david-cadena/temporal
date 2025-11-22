#hacemos un inport de flask que es el framework sobre el que se creo nuestra pagina
from flask import Flask, render_template, request, flash, redirect, url_for, session
"""hacemos un import a psycopg2-bynary que es la libreria que nos permite trabajar bases
de datos y usamos la vercion bynary por que esta si es compatible con las ultimas versiones
de python"""
import psycopg2 as ps
#importamos email_validator que nos permite enviar correos para nuestro sistema de validacion
from email_validator import validate_email, EmailNotValidError
from itsdangerous import URLSafeTimedSerializer
"""esta libreria le permite a la pagina conectarse a el correo de la empresa
para mandar los correos automaticamente"""
import smtplib
#libreria para poder generar codigos de verificacion de manera aleatoria
import random
#estas dos librerias nos permiten definir una estructura para los correos que se enviaran
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
"""estos extras son para permitir generar sesiones para los usuarios y
asi no lleguen a mezclarse los datos o a provocar errores"""
import psycopg2.extras
"""esta es una de las librerias mas importantes de la pagina
pues esta es la que permite codificar las contraseñas de los usuarios para que estas esten
seguras y no guardar las contraseñas tal cual en la base de datos sino que guardarlas
codificadas esto para mas seguridad de los usuarios"""
from werkzeug.security import generate_password_hash, check_password_hash
"""esta importacion nos permite trabajar con elementos de el sistema para ciertas
funciones de  la pagina""" 
import os
#libreria para obtener la ip local del usuario
import socket

app=Flask(__name__)
"""asicna a la palabra app la instancia de flask instancia que permite
el servidor para que la app sea accesible desde la red"""
app.secret_key = "GcWqCD7N4gueHr6LakfWrNNkKIQUYKYy"
"""esta es una clave que protege las sesiones de los usuarios he impide modificaciones
para asi asegurar su seguridad y privacidad"""

@app.route("/")
def index():
    return render_template("index.html")
"""al una persona intentar acceder a nuestra pagina esto crea una solicitud y 
ante esta solicitud retornamos una ruta para que el navegador de esta persona la dirija
hacia nuestro index que es nuestra menu de inicio"""

def guardar_ip(correo): #funcion para guardar la ip del usuario
    ip_local = socket.gethostbyname(socket.gethostname()) #se obtiene la ip local del usuario
    db=conectar() #se conecta a la base de datos
    cursor=db.cursor(cursor_factory=psycopg2.extras.RealDictCursor) #se crea un cursor
    cursor.execute('SELECT ip_usuario FROM "USUARIOS" WHERE correo_usuario = %s', (correo,))
    ip=cursor.fetchone() #se obtiene la ip registrada en la base de datos
    if check_password_hash(ip["ip_usuario"], ip_local)==False:
        """se verifica si la ip guardada en la base de datos es diferente a la ip actual"""
        ip_local=generate_password_hash(ip_local) #se encripta la ip local
        cursor.execute('UPDATE "USUARIOS" SET ip_usuario = %s WHERE correo_usuario = %s', (ip_local, correo))
        """se actualiza la ip en la base de datos"""
        db.commit() #se guardan los cambios
        db.close() #se cierra la base de datos
        cursor.close() #se cierra el cursor
        codigo=correo_validacion(correo) #se envia un correo de verificacion
        if codigo:
            session["codigo_verificacion"]=str(codigo)
            session["correo_usuario"]=correo
            return redirect(url_for("mandar_codigo"))
        flash("No se pudo enviar el codigo, intente despues", "danger")
        return redirect(url_for("mandar_codigo"))
    session["correo_usuario"]=correo
    return redirect(url_for("inicio"))

def conectar(): #creamos una funcion para conectarnos con la base de datos
    try:
        db = ps.connect(
            host="localhost",
            port="5432",
            user="postgres",
            password="123456",
            database="TeleRin"
        ) #le damos los datos de nuestra base de datos para que intente conectarce a la misma
        return db
    except:
        print("Error al conectar") 
        """en caso tal de que no pueda conectarse entonces nos imprime lo siguiente"""

@app.route("/registrarse", methods=["GET", "POST"])
#generamos una ruta para que los usuarios puedan acceder al formulario de registro
def registrarse(): #creamos la funcion para guardar los datos ingresados en el formulario
    if request.method == "POST":
        nombre_us=request.form["nombre_usuario"]
        correo_us=request.form["correo_usuario"]
        contraseña_us=request.form["contraseña_usuario"]
        """obtenemos los datos ingresados en el formulario y le asignamos una variable a
        cada uno de estos"""
        db=conectar()
        """usamos la funcion creada anteriormente para conectarnos y subir 
        los datos a la base de datos"""
        cursor=db.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        """creamos un cursor que es la herramienta para interactuar con la base de datos y 
        asi poder hacer consultas, subir datos, entre otros"""
        try:#se hace un try que contenga toda la fucionalidad de enviar correos de verificacion
            validacion=validate_email(correo_us)
            """se valida el formato de el correo ingresado sea correcto y en caso de que no
            lo sea este arrojara error razon por la cual esta contenido en un try"""
            correo_usuario=validacion.email 
            """este codigo normaliza el correo cambiando mayusculas por minusculas y
            dejandolo listo para que el programa lo acepte"""
            cursor.execute('SELECT correo_usuario FROM "USUARIOS" WHERE correo_usuario = %s', (correo_usuario,))
            """usando el cursor generado anterior mente busca en la base de datos un correo 
            igual al correo ingresado por el usuario"""
            if cursor.fetchone():
                """el .fetchone obtiene la primera fila que devolvio la consulta que de
                haber un correo igual al que ingreso el usuario entonces devuelve ese correo 
                y ejecuta el if"""
                cursor.close()#cierra el cursor
                db.close()#cierra la coneccion con la base de datos
                flash("Correo ya registrado", "warning")
                """envia un mensaje a flask de que el correo ya esta registrado"""
                return redirect(url_for("registrar_usuario"))#retorna a la pestaña anterior
            else:
                """en caso tal de que el correo no este en la base de datos devolvera un 
                none por lo cual pasara a ejecutarce el else"""
                if len(contraseña_us) < 8:#se verifica si la contraseña ingresada tiene menos de 8 caracteres
                    cursor.close()#se cierra el cursor
                    db.close()#se cierra la coneccion con la base de datos
                    flash("La contraseña debe tener al menos 8 caracteres", "danger")
                    return redirect(url_for("registrar_usuario"))
                """se devuelve al usuario a la zona de registro y se le notifica que la
                contraseña debe tener mas de 8 caracteres"""
                contraseña_us=generate_password_hash(contraseña_us)
                """se crea el hash de la contraseña de el usuario que es encriptar
                la contraseña para asi guardar la contraseña sifrada en la base de datos y
                evitar vulnerabilidades de seguridad"""
                valores=(nombre_us, correo_usuario, contraseña_us)
                #se guardan los datos de el usuario en una variable
                sql='INSERT INTO "USUARIOS" (nombre_usuario, correo_usuario, contraseña_usuario) VALUES (%s, %s, %s)'
                #se usa el metodo para introducir datos en la base de datos
                cursor.execute(sql,valores)
                #el cursor ejecuta la orden para guardar estos datos
                db.commit() #se guardan estos cambios
                codigo=correo_validacion(correo_usuario)
                if codigo:
                    session["codigo_verificacion"]=str(codigo)
                    session["correo_usuario"]=correo_usuario
                    return redirect(url_for("mandar_codigo"))
                """se verifica si se ha enviado el correo con el codigo de verificacion 
                y en caso tal se envia al usuario a donde puede ingresar el codigo"""
                flash("No se pudo enviar el codigo, intente despues", "danger")
                return redirect(url_for("mandar_codigo"))
            """en caso tal no sea posible se le notifica al usuario que no fue posible 
            enviar el correo y que lo intente mas tarde y se le retorna a la funcion
            mandar codigo"""
        except EmailNotValidError:
            flash("Email no valido", "danger")
            return redirect(url_for("registrar_usuario"))
        """en caso tal que el email no sea valido se retornara al usuario a el formulario de registro y se le notificara de esto"""
    return "error"#en caso tal el metodo del formulario no sea post entonces retornara error

"""esta es la seccion de rutas y funciones de el codigo, aqui se declaran ciertas rutas 
y funciones llamadas anteriormente"""

@app.route("/registrar_usuario")
def registrar_usuario():
    return render_template("registrarse/registrarse.html")
"""esta es la ruta hacia el formulario para que los nuevos usuarios puedan registrarse"""

@app.route("/iniciar_sesion")
def iniciar_sesion():
    return render_template("iniciar_sesion/iniciar_sesion.html")
"""esta es la ruta hacia el formulario para que los usuarios que ya tienen una cuenta 
creda puedan iniciar sesion"""

def correo_validacion(correo):#funcion para enviar el correo de verificacion a los usuarios
    emisor="telerincontac@gmail.com"#se define la direccion de correo que envia el correo
    verficacion="emej vpkm srqe rkzn"#el codigo de esta direccion de correo necerario para poder enviar correos
    server="smtp.gmail.com"#el servidor necesario para enviar los correos
    port=587#el puerto de el servidor
    receptor=correo#la direccion de correo receptora
    codigo=random.randint(100000,999999)#generador de el codigo de verificacion
    mensaje=MIMEMultipart()#crea el objeto de correo y permite que tenga codigo html
    mensaje["From"]=emisor#de quien es el mensaje o quien lo envia
    mensaje["To"]=receptor#para quien es el mensaje
    mensaje["Subject"]=f"Codigo de verificacion TeleRin: {codigo}"#el mensaje principal de el correo
    cuerpo=f""" <!DOCTYPE html>
                <html lang="en">
                <body>
                <h1>Codigo De Verificacion</h1>
                <p>Tu codigo de verificacion es: {codigo}</p>
                </body>
                </html> """
    mensaje.attach(MIMEText(cuerpo, "html"))#la estructuracion principal de el correo
    try:
        with smtplib.SMTP(server, port) as smtp:
            """se crea una coneccion con el servidor de gmail usando whith para que esta
            coneccion se cierre automaticamente el terminar"""
            smtp.starttls()
            """se encripta la coneccion para que nadie pueda ver el contenido de el correo"""
            smtp.login(emisor, verficacion)
            """verificas ante gmail con tu correo y clave que si eres tu como si 
            estuvieras iniciando sesion"""
            smtp.send_message(mensaje)
            """envia el correo completo armado anteriormente"""
            return codigo
        """retorna el codigo de verificacion indicando que todo salio bien"""
    except Exception as e:
        return False
    """en caso tal halla un error y el correo no se pueda enviar retorna false
    indicando que no se pudo enviar conteniendo asi cualquier posible error"""
    
@app.route("/mandar_codigo")
def mandar_codigo():
    return render_template("iniciar_sesion/codigo_verificacion.html")
"""retorna al usuario hacia la ruta ingresar su codigo de verificacion """
            

@app.route("/inicio_usuario", methods=["GET", "POST"]) #se define la ruta que dirige al template para iniciar sesion
def inicio_usuario():#se define la funcion para iniciar sesion
    if request.method=="POST":#se verifica que el formulario sea de metodo post
        correo=request.form["correo_usuario"]
        contraseña=request.form.get('contrasena_usuario')
        """se obtiene el correo y contraseña ingresado por el usuario en el formulario
        y se asicnan cada uno a una bariable"""
        db=conectar()#se genera la coneccion con la base de daatos
        cursor=db.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        """se genera un cursor para interactuar con la base de datos pero se usa el 
        RealDictCursor para que devuelva las consultas como diccionarios y no como tuplas"""
        cursor.execute('SELECT contraseña_usuario FROM "USUARIOS" WHERE correo_usuario = %s', (correo,))
        """se le pide a la base de datos que muestre la contraseña de usuarios de la 
        tabla usuarios que su correo sea igual al correo ingresado"""
        usuario = cursor.fetchone()
        """obtenemos la contraseña de el usuario"""
        if usuario and check_password_hash(usuario["contraseña_usuario"], contraseña):
            """se verifica que el usuario exista y que la contraseña ingresada sea igual
            a la contraseña que se encuentra en la contraseña guardada"""
            codigo=correo_validacion(correo)
            """se envia un correo con codigo de verificacion usando la funcion 
            creada anteriormente"""
            if codigo:
                session["codigo_verificacion"]=str(codigo)#guarda el codigo de verificacion como un str en la sesion
                session["correo_usuario"]=correo
                return redirect(url_for("mandar_codigo"))
            """se guardan estos datos temporalmente y se dirige al usuario hacia
            el direccionamiento de mandar codigo creado anteriormente"""
            
            flash("No se pudo enviar el codigo, intente despues", "danger")
            return redirect(url_for("iniciar_sesion"))
        """si no es posible lo anterior se le notifica al usuario que
        no se pudo enviar el codigo y se le retorna a inicio de sesion para que vuelva a intentarlo"""
        
        flash("Contraseña o correo incorrectos", "danger")
        return redirect(url_for("iniciar_sesion")) 
    """en caso tal la los datos ingresados no puedan ser encontrados en la base de datos 
    rntonces se le notificara al usuario que alguno de los datos ingresados es incorrecto y 
    se le retorna para que buelva a ingresar sus datos"""
    
    return "error"#si el formulario no es de metodo post entonces se marca como error para contener posibles fallos

@app.route("/verificar_codigo", methods=["GET","POST"])#se establece la ruta para comprobar el codigo de verificacion
def verificar_codigo():#se crea la funcion para realizar la verificacion
    if request.method=="POST":#se garantiza de que el formulario de la verificacion de el codigo sea de metodo post
        codigo_us=request.form["codigo_usuario"]#se obtiene el codigo ingresado y se asigna a una variable
        codigo=session.get("codigo_verificacion")#se asigna a una variable el codigo generado
        correo_us=session.get("correo_usuario")#se asicna a una variable el correo de la sesion de el usuario
        if codigo_us==codigo:#se comprueva si el codigo ingresado es igual al generado
            db=conectar()#se establece una coneccion con la base de datos
            cursor=db.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
            """se genera un cursor para interactuar con la base de datos pero se usa el 
            RealDictCursor para que devuelva las consultas como diccionarios y no como tuplas"""
            cursor.execute('SELECT nombre_usuario, correo_usuario FROM "USUARIOS" WHERE correo_usuario = %s', (correo_us,))
            """se obtienen los datos de el usuario de la base de datos"""
            usuario=cursor.fetchone()
            """trae solo la primera fila que coincida con el dato de busqueda
            que en este caso es el correo"""
            cursor.close()#se cierra el cursor
            db.close()#se cierra la base de datos
            session.pop("codigo_verificacion", None)
            """se elimina el codigo de verificacion de la sesion para que no pueda volver a ser usado"""
            return redirect(url_for("inicio"))#retorna al usuario al inicio
        else:#en caso tal el codigo sea incorrecto
            flash("Codigo incorrecto", "danger")
            return redirect(url_for("mandar_codigo"))#se notifica de el error y se rerna al usuario para que ingrese el codigo nuevamente
    return "error"#si el formulario no es de metodo post entonces se marca como error para contener posibles fallos

@app.route("/inicio")#ruta de inicio de el usuario despues de registrarse o iniciar sesion
def inicio():#se establece la funcion para elinicio de la pagina
    usuario = session.get("correo_usuario")#se obtiene el dato de el correo de la sesion
    db=conectar()#se genera una coneccion a base de datos
    cursor=db.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
    """se genera un cursor para interactuar con la base de datos pero se usa el 
    RealDictCursor para que devuelva las consultas como diccionarios y no como tuplas"""
    cursor.execute('SELECT nombre_usuario, correo_usuario, foto_perfil_usuario FROM "USUARIOS" WHERE correo_usuario = %s', (usuario,))
    """se obtienen los datos  de el usuario de la base de datos"""
    usuario=cursor.fetchone()
    """trae solo la primera fila que coincida con el dato de busqueda"""
    
    cursor.close()#se cierra el cursor
    db.close()#se cierra la coneccion con la base de datos
    return render_template("inicio.html", usuario=usuario, imagen_url=usuario["foto_perfil_usuario"])
"""se retorna al usuario al teemplate de inicioy se envia la direccion de donde se almacena
la imagen de perfil de el usuario para asi poder mostrarla"""

@app.route("/guardar_foto", methods=["POST"])#ruta para que los usuarios suvan sus fotos de perfil
def guardar_foto():#se crea la funcion para guardar las fotos subidas por los usuarios
    if request.method!="POST":#se garantiza de que el formulario para suvir tu foto sea de metodo post
        flash("Metodo no permitido", "danger")
        return redirect(url_for("inicio"))
    """en caso tal de no serlo se envia un mensage de que el metodo 
    no esta permitido y se devuelve el usuario a el inicio"""
    
    direccion_proyecto=os.getcwd()#se obtiene la ruta de el proyecto
    usuario=session.get("correo_usuario")#se obtienen el usuario actual
    if 'imagen' not in request.files:
        flash("No se seleccionó ningún archivo", "danger")
        return redirect(url_for("inicio"))
    """se verifica si se subio un archivo y en caso tal que no se notifica esto 
    y se redirige al inicio al usuario"""
    
    file = request.files['imagen']#se obtiene el archivo subidon por el usuario
    
    if file.filename == '':
        flash("No se seleccionó ningún archivo", "danger")
        return redirect(url_for("inicio"))
    """si el nombre de el archivo esta basio entonces el usuario no selecciono 
    nada y se notifica de esto para despues regresarlo al inicio"""
    
    if file:
        
        ruta_guardado = os.path.join('static', 'perfil', f"{usuario}_perfil.jpg")
        """se define la ruta de el archivo y su nombre"""
        ruta_completa= os.path.join(direccion_proyecto, ruta_guardado)
        """guarda la ruta final para poder acceder a la foto de perfil"""
        file.save(ruta_completa)
        """guarda el archivo lo cual podriamos entender como un 'guardar combios'
        aunque esto no seria muy correcto"""
        flash("Foto de perfil actualizada", "success")#manda el mensaje al usuario de que se guardo la foto correctamente
        db=conectar()#inicia una coneccion con base de datos
        cursor=db.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        """se genera un cursor para interactuar con la base de datos pero se usa el 
    RealDictCursor para que devuelva las consultas como diccionarios y no como tuplas"""
        cursor.execute('UPDATE "USUARIOS" SET foto_perfil_usuario = %s WHERE correo_usuario = %s', (ruta_guardado, usuario))
        """guarda en la base de datos la ruta de su foro de perfil en los datos de el usuario"""
        db.commit()#guarda los cambios en la base de datos
        cursor.close()#cierra el cursor
        db.close()#cierra la coneccion con la base de datos
        return redirect(url_for("inicio"))#retorna al usuario al inicio

if __name__=="__main__":
    app.run(debug=True)
    """mantiene la pagina en modo de debug, modo que hace que cualquier cambio que se guarde
    automaticamente se vea reflejado en la pagina"""