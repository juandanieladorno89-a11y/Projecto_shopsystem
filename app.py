from flask import Flask, request, jsonify, session
from flask_cors import CORS
import oracledb
import hashlib
import os
import smtplib
import random
import string
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from datetime import datetime, timedelta

app = Flask(__name__)
app.secret_key = os.urandom(24)
CORS(app, origins=["http://127.0.0.1:5500", "http://localhost:5500"], supports_credentials=True)

# Configuración de Oracle
DB_CONFIG = {
    "user": "shopsystem",
    "password": "ShopSystem2025",
    "dsn": "localhost:1522/XEPDB1"
}

# Configuración de correo 🔴 CAMBIA ESTOS DATOS 🔴
EMAIL_CONFIG = {
    "smtp_server": "smtp.gmail.com",
    "smtp_port": 465,
    "email": "shopsystem462@gmail.com",
    "password": "rugy gquv mvdc abeq"
}

def get_db_connection():
    try:
        conn = oracledb.connect(
            user=DB_CONFIG["user"],
            password=DB_CONFIG["password"],
            dsn=DB_CONFIG["dsn"]
        )
        return conn
    except Exception as e:
        print(f"Error de conexión: {e}")
        return None

def generar_codigo():
    """Genera un código de verificación de 6 dígitos"""
    return ''.join(random.choices(string.digits, k=6))

def enviar_codigo_verificacion(correo_destino, codigo, nombre_usuario, user_id, password):
    """Envía un correo con el código de verificación y los datos de acceso"""
    try:
        mensaje = MIMEMultipart()
        mensaje['From'] = EMAIL_CONFIG["email"]
        mensaje['To'] = correo_destino
        mensaje['Subject'] = "🔐 Verifica tu cuenta - ShopSystem"
        
        cuerpo = f"""
        <html>
        <body style="font-family: Arial, sans-serif; background-color: #0a0e1a; padding: 20px;">
            <div style="max-width: 500px; margin: 0 auto; background: #1a2a3a; border-radius: 20px; padding: 30px; border: 1px solid #00ffcc;">
                <h1 style="color: #00ffcc; text-align: center;">⚡ ShopSystem</h1>
                <h2 style="color: white; text-align: center;">¡Hola {nombre_usuario}!</h2>
                <p style="color: #ccc; text-align: center;">Gracias por registrarte en ShopSystem.</p>
                
                <div style="background: #0a0e1a; padding: 15px; border-radius: 10px; margin: 20px 0;">
                    <p style="color: #00ffcc; margin: 5px 0;"><strong>🔑 TUS DATOS DE ACCESO:</strong></p>
                    <p style="color: white; margin: 5px 0;">ID de usuario: <strong style="color: #00ffcc;">{user_id}</strong></p>
                    <p style="color: white; margin: 5px 0;">Contraseña: <strong style="color: #00ffcc;">{password}</strong></p>
                    <p style="color: #888; font-size: 12px; margin-top: 10px;">⚠️ Guarda esta información en un lugar seguro.</p>
                </div>
                
                <p style="color: #ccc; text-align: center;">Tu código de verificación es:</p>
                <div style="background: #0a0e1a; padding: 15px; border-radius: 10px; text-align: center; margin: 20px 0;">
                    <h1 style="color: #00ffcc; font-size: 36px; letter-spacing: 5px;">{codigo}</h1>
                </div>
                <p style="color: #888; text-align: center; font-size: 14px;">Este código expira en <strong>15 minutos</strong>.</p>
                <p style="color: #888; text-align: center; font-size: 12px;">Si no solicitaste este registro, ignora este correo.</p>
                <hr style="border-color: #2a3a4a;">
                <p style="color: #666; text-align: center; font-size: 12px;">ShopSystem - Tecnología a tu alcance</p>
            </div>
        </body>
        </html>
        """
        
        mensaje.attach(MIMEText(cuerpo, 'html'))
        
        with smtplib.SMTP_SSL(EMAIL_CONFIG["smtp_server"], EMAIL_CONFIG["smtp_port"]) as server:
            server.login(EMAIL_CONFIG["email"], EMAIL_CONFIG["password"])
            server.send_message(mensaje)
        
        print(f"✅ Correo enviado a {correo_destino} con código {codigo}")
        return True
        
    except Exception as e:
        print(f"❌ Error al enviar correo: {e}")
        return False

@app.route("/api/login", methods=["POST"])
def login():
    data = request.json
    username = data.get("username")
    password = data.get("password")
    
    if not username or not password:
        return jsonify({"success": False, "message": "Usuario y contraseña requeridos"}), 400
    
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión a BD"}), 500
    
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id_usuario, nombre, tipo_usuario, contrasena, email_verificado
            FROM Usuario
            WHERE id_usuario = :1
        """, [username])
        
        user = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if user:
            user_id, nombre, tipo_usuario, stored_password, email_verificado = user
            
            # Verificar si el correo está verificado (solo para compradores nuevos)
            if tipo_usuario == "COMPRADOR" and email_verificado != 'S':
                return jsonify({"success": False, "message": "⚠️ Cuenta no verificada. Revisa tu correo."}), 401
            
            expected = f"Pass{username}#"
            
            if password == expected or password == stored_password:
                session["user_id"] = user_id
                session["nombre"] = nombre
                session["tipo_usuario"] = tipo_usuario
                
                if tipo_usuario == "COMPRADOR":
                    redirect_url = "/frontend/productos.html"
                elif tipo_usuario == "VENDEDOR":
                    redirect_url = "/frontend/vendedor.html"
                elif tipo_usuario == "ADMIN":
                    redirect_url = "/frontend/admin.html"
                else:
                    redirect_url = "/frontend/productos.html"
                
                return jsonify({
                    "success": True,
                    "user": {
                        "id": user_id,
                        "nombre": nombre,
                        "tipo": tipo_usuario
                    },
                    "redirect": redirect_url
                })
        
        return jsonify({"success": False, "message": "Credenciales incorrectas"}), 401
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/registro", methods=["POST"])
def registro():
    data = request.json
    nombre = data.get("nombre")
    correo = data.get("correo")
    telefono = data.get("telefono")
    direccion = data.get("direccion")
    password = data.get("password")
    
    if not all([nombre, correo, telefono, direccion, password]):
        return jsonify({"success": False, "message": "Todos los campos son obligatorios"}), 400
    
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión a BD"}), 500
    
    try:
        cursor = conn.cursor()
        
        # Verificar si el correo ya existe
        cursor.execute("SELECT COUNT(*) FROM Usuario WHERE correo = :1", [correo])
        if cursor.fetchone()[0] > 0:
            cursor.close()
            conn.close()
            return jsonify({"success": False, "message": "El correo ya está registrado"}), 400
        
        # Obtener el siguiente ID
        cursor.execute("""
            SELECT 'U' || LPAD(TO_NUMBER(MAX(SUBSTR(id_usuario,2))) + 1, 4, '0')
            FROM Usuario
            WHERE id_usuario LIKE 'U%'
        """)
        next_id = cursor.fetchone()[0]
        if not next_id:
            next_id = "U0001"
        
        # Generar código de verificación
        codigo = generar_codigo()
        fecha_expiracion = datetime.now() + timedelta(minutes=15)
        
        # Insertar usuario con estado PENDIENTE
        cursor.execute("""
            INSERT INTO Usuario (
                id_usuario, nombre, correo, contrasena, telefono, 
                fecha_registro, estado_usuario, tipo_usuario,
                email_verificado, codigo_verificacion, codigo_expiracion
            ) VALUES (
                :1, :2, :3, :4, :5, SYSDATE, 'PENDIENTE', 'COMPRADOR',
                'N', :6, :7
            )
        """, [next_id, nombre, correo, password, telefono, codigo, fecha_expiracion])
        
        # Insertar en Comprador
        comprador_id = "C" + next_id[1:]
        cursor.execute("""
            INSERT INTO Comprador (id_comprador, id_usuario, direccion_envio, metodo_pago_preferido)
            VALUES (:1, :2, :3, 'TARJETA')
        """, [comprador_id, next_id, direccion])
        
        # Insertar Carrito
        carrito_id = "CA" + next_id[1:]
        cursor.execute("""
            INSERT INTO Carrito (id_carrito, id_usuario, fecha_creacion)
            VALUES (:1, :2, SYSDATE)
        """, [carrito_id, next_id])
        
        conn.commit()
        
        # Enviar correo con el código y los datos de acceso
        email_enviado = enviar_codigo_verificacion(correo, codigo, nombre, next_id, password)
        
        cursor.close()
        conn.close()
        
        if email_enviado:
            return jsonify({
                "success": True,
                "message": "Registro exitoso. Revisa tu correo para verificar tu cuenta.",
                "user_id": next_id,
                "requiere_verificacion": True
            })
        else:
            return jsonify({
                "success": True,
                "message": "Registro exitoso, pero no se pudo enviar el correo. Contacta a soporte.",
                "user_id": next_id,
                "requiere_verificacion": True
            })
        
    except Exception as e:
        conn.rollback()
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/verificar_codigo", methods=["POST"])
def verificar_codigo():
    data = request.json
    user_id = data.get("user_id")
    codigo = data.get("codigo")
    
    if not user_id or not codigo:
        return jsonify({"success": False, "message": "ID de usuario y código requeridos"}), 400
    
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión"}), 500
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id_usuario, codigo_verificacion, codigo_expiracion, email_verificado
            FROM Usuario
            WHERE id_usuario = :1
        """, [user_id])
        
        row = cursor.fetchone()
        
        if not row:
            return jsonify({"success": False, "message": "Usuario no encontrado"}), 404
        
        user_id_db, codigo_db, expiracion, verificado = row
        
        if verificado == 'S':
            return jsonify({"success": False, "message": "La cuenta ya fue verificada"}), 400
        
        if expiracion < datetime.now():
            return jsonify({"success": False, "message": "El código ha expirado. Solicita uno nuevo."}), 400
        
        if codigo != codigo_db:
            return jsonify({"success": False, "message": "Código incorrecto"}), 400
        
        cursor.execute("""
            UPDATE Usuario 
            SET email_verificado = 'S', 
                estado_usuario = 'ACTIVO',
                codigo_verificacion = NULL,
                codigo_expiracion = NULL
            WHERE id_usuario = :1
        """, [user_id])
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({
            "success": True,
            "message": "✅ ¡Cuenta verificada! Ahora puedes iniciar sesión."
        })
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/reenviar_codigo", methods=["POST"])
def reenviar_codigo():
    data = request.json
    user_id = data.get("user_id")
    
    if not user_id:
        return jsonify({"success": False, "message": "ID de usuario requerido"}), 400
    
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión"}), 500
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT id_usuario, nombre, correo, email_verificado, contrasena
            FROM Usuario
            WHERE id_usuario = :1
        """, [user_id])
        
        row = cursor.fetchone()
        
        if not row:
            return jsonify({"success": False, "message": "Usuario no encontrado"}), 404
        
        user_id_db, nombre, correo, verificado, contrasena = row
        
        if verificado == 'S':
            return jsonify({"success": False, "message": "La cuenta ya está verificada"}), 400
        
        nuevo_codigo = generar_codigo()
        nueva_expiracion = datetime.now() + timedelta(minutes=15)
        
        cursor.execute("""
            UPDATE Usuario 
            SET codigo_verificacion = :1, codigo_expiracion = :2
            WHERE id_usuario = :3
        """, [nuevo_codigo, nueva_expiracion, user_id])
        
        conn.commit()
        cursor.close()
        conn.close()
        
        # Reenviar correo con código Y datos de acceso
        enviar_codigo_verificacion(correo, nuevo_codigo, nombre, user_id, contrasena)
        
        return jsonify({
            "success": True,
            "message": "✅ Se ha enviado un nuevo código a tu correo"
        })
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

# ============================================================
# ENDPOINTS PARA EL CARRITO DE COMPRAS
# ============================================================

@app.route("/api/carrito", methods=["GET"])
def get_carrito():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "No has iniciado sesión"}), 401
    
    user_id = session["user_id"]
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión"}), 500
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("SELECT id_carrito FROM Carrito WHERE id_usuario = :1", [user_id])
        row = cursor.fetchone()
        
        if not row:
            return jsonify({"success": True, "productos": [], "total": 0})
        
        carrito_id = row[0]
        
        cursor.execute("""
            SELECT 
                cd.id_carrito_detalle,
                p.id_producto,
                p.nombre,
                p.precio,
                cd.cantidad,
                (p.precio * cd.cantidad) as subtotal,
                p.stock,
                v.nombre_tienda,
                p.imagen_url
            FROM Carrito_Detalle cd
            JOIN Producto p ON cd.id_producto = p.id_producto
            JOIN Vendedor v ON p.id_vendedor = v.id_vendedor
            WHERE cd.id_carrito = :1
            ORDER BY cd.id_carrito_detalle
        """, [carrito_id])
        
        productos = []
        total = 0
        for row in cursor:
            subtotal = float(row[5])
            total += subtotal
            productos.append({
                "detalle_id": row[0],
                "producto_id": row[1],
                "nombre": row[2],
                "precio": float(row[3]),
                "cantidad": row[4],
                "subtotal": subtotal,
                "stock_disponible": row[6],
                "tienda": row[7],
                "imagen_url": row[8] if row[8] else None
            })
        
        cursor.close()
        conn.close()
        
        return jsonify({
            "success": True,
            "productos": productos,
            "total": round(total, 2),
            "carrito_id": carrito_id
        })
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/carrito/agregar", methods=["POST"])
def agregar_al_carrito():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "No has iniciado sesión"}), 401
    
    data = request.json
    producto_id = data.get("producto_id")
    cantidad = data.get("cantidad", 1)
    
    if not producto_id:
        return jsonify({"success": False, "message": "Producto no especificado"}), 400
    
    if cantidad < 1:
        return jsonify({"success": False, "message": "La cantidad debe ser mayor a 0"}), 400
    
    user_id = session["user_id"]
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión"}), 500
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("SELECT stock, nombre FROM Producto WHERE id_producto = :1", [producto_id])
        row = cursor.fetchone()
        if not row:
            return jsonify({"success": False, "message": "Producto no encontrado"}), 404
        
        stock_disponible = row[0]
        nombre_producto = row[1]
        
        if cantidad > stock_disponible:
            return jsonify({
                "success": False, 
                "message": f"Solo hay {stock_disponible} unidades disponibles de {nombre_producto}"
            }), 400
        
        cursor.execute("SELECT id_carrito FROM Carrito WHERE id_usuario = :1", [user_id])
        row = cursor.fetchone()
        
        if not row:
            return jsonify({"success": False, "message": "Carrito no encontrado"}), 404
        
        carrito_id = row[0]
        
        cursor.execute("""
            SELECT id_carrito_detalle, cantidad 
            FROM Carrito_Detalle 
            WHERE id_carrito = :1 AND id_producto = :2
        """, [carrito_id, producto_id])
        
        existing = cursor.fetchone()
        
        if existing:
            detalle_id = existing[0]
            nueva_cantidad = existing[1] + cantidad
            
            if nueva_cantidad > stock_disponible:
                return jsonify({
                    "success": False,
                    "message": f"Stock insuficiente. Máximo disponible: {stock_disponible}"
                }), 400
            
            cursor.execute("""
                UPDATE Carrito_Detalle 
                SET cantidad = :1 
                WHERE id_carrito_detalle = :2
            """, [nueva_cantidad, detalle_id])
        else:
            cursor.execute("""
                SELECT 'CD' || LPAD(NVL(MAX(TO_NUMBER(SUBSTR(id_carrito_detalle,3))), 0) + 1, 6, '0')
                FROM Carrito_Detalle
            """)
            new_id = cursor.fetchone()[0]
            
            cursor.execute("""
                INSERT INTO Carrito_Detalle (id_carrito_detalle, id_carrito, id_producto, cantidad)
                VALUES (:1, :2, :3, :4)
            """, [new_id, carrito_id, producto_id, cantidad])
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({
            "success": True,
            "message": f"✅ {cantidad} x {nombre_producto} agregado al carrito"
        })
        
    except Exception as e:
        conn.rollback()
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/carrito/actualizar", methods=["PUT"])
def actualizar_carrito():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "No has iniciado sesión"}), 401
    
    data = request.json
    detalle_id = data.get("detalle_id")
    cantidad = data.get("cantidad")
    
    if not detalle_id:
        return jsonify({"success": False, "message": "Detalle no especificado"}), 400
    
    if cantidad is None or cantidad < 0:
        return jsonify({"success": False, "message": "Cantidad inválida"}), 400
    
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión"}), 500
    
    try:
        cursor = conn.cursor()
        
        if cantidad == 0:
            cursor.execute("""
                DELETE FROM Carrito_Detalle 
                WHERE id_carrito_detalle = :1
            """, [detalle_id])
        else:
            cursor.execute("""
                SELECT p.stock, p.nombre
                FROM Carrito_Detalle cd
                JOIN Producto p ON cd.id_producto = p.id_producto
                WHERE cd.id_carrito_detalle = :1
            """, [detalle_id])
            row = cursor.fetchone()
            
            if row and cantidad > row[0]:
                return jsonify({
                    "success": False,
                    "message": f"Stock insuficiente para {row[1]}. Solo hay {row[0]} unidades"
                }), 400
            
            cursor.execute("""
                UPDATE Carrito_Detalle 
                SET cantidad = :1 
                WHERE id_carrito_detalle = :2
            """, [cantidad, detalle_id])
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({"success": True, "message": "Carrito actualizado"})
        
    except Exception as e:
        conn.rollback()
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/carrito/eliminar", methods=["DELETE"])
def eliminar_del_carrito():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "No has iniciado sesión"}), 401
    
    data = request.json
    detalle_id = data.get("detalle_id")
    
    if not detalle_id:
        return jsonify({"success": False, "message": "Detalle no especificado"}), 400
    
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión"}), 500
    
    try:
        cursor = conn.cursor()
        cursor.execute("DELETE FROM Carrito_Detalle WHERE id_carrito_detalle = :1", [detalle_id])
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({"success": True, "message": "Producto eliminado del carrito"})
        
    except Exception as e:
        conn.rollback()
        return jsonify({"success": False, "message": str(e)}), 500

# ============================================================
# ENDPOINTS PARA VENDEDORES
# ============================================================

@app.route("/api/mis_productos", methods=["GET"])
def mis_productos():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "No has iniciado sesión"}), 401
    
    user_id = session["user_id"]
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión"}), 500
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("SELECT id_vendedor FROM Vendedor WHERE id_usuario = :1", [user_id])
        row = cursor.fetchone()
        
        if not row:
            return jsonify({"success": False, "message": "No eres un vendedor registrado"}), 403
        
        vendedor_id = row[0]
        
        cursor.execute("""
            SELECT 
                p.id_producto,
                p.nombre,
                p.precio,
                p.stock,
                p.descripcion,
                p.estado_producto,
                p.tipo_producto,
                p.fecha_publicacion,
                c.nombre_categoria,
                p.imagen_url
            FROM Producto p
            JOIN Categoria c ON p.id_categoria = c.id_categoria
            WHERE p.id_vendedor = :1
            ORDER BY p.fecha_publicacion DESC
        """, [vendedor_id])
        
        productos = []
        for row in cursor:
            productos.append({
                "id": row[0],
                "nombre": row[1],
                "precio": float(row[2]),
                "stock": row[3],
                "descripcion": row[4] or "",
                "estado": row[5],
                "tipo": row[6],
                "fecha_publicacion": str(row[7]),
                "categoria": row[8],
                "imagen_url": row[9] if row[9] else None
            })
        
        cursor.close()
        conn.close()
        
        return jsonify({"success": True, "productos": productos, "vendedor_id": vendedor_id})
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/categorias", methods=["GET"])
def get_categorias():
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión"}), 500
    
    try:
        cursor = conn.cursor()
        # ✅ SOLO categorías de tecnología
        cursor.execute("""
            SELECT id_categoria, nombre_categoria 
            FROM Categoria 
            WHERE id_categoria IN ('CAT001', 'CAT012', 'CAT013', 'CAT016', 'CAT017')
            ORDER BY nombre_categoria
        """)
        
        categorias = []
        for row in cursor:
            categorias.append({
                "id": row[0],
                "nombre": row[1]
            })
        
        cursor.close()
        conn.close()
        return jsonify({"success": True, "categorias": categorias})
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/producto", methods=["POST"])
def crear_producto():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "No has iniciado sesión"}), 401
    
    data = request.json
    nombre = data.get("nombre")
    precio = data.get("precio")
    stock = data.get("stock", 0)
    descripcion = data.get("descripcion", "")
    id_categoria = data.get("id_categoria")
    tipo_producto = data.get("tipo_producto", "FISICO")
    imagen_url = data.get("imagen_url", "")
    
    if not nombre or not precio or not id_categoria:
        return jsonify({"success": False, "message": "Nombre, precio y categoría son obligatorios"}), 400
    
    if precio <= 0:
        return jsonify({"success": False, "message": "El precio debe ser mayor a 0"}), 400
    
    if stock < 0:
        return jsonify({"success": False, "message": "El stock no puede ser negativo"}), 400
    
    user_id = session["user_id"]
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión"}), 500
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("SELECT id_vendedor FROM Vendedor WHERE id_usuario = :1", [user_id])
        row = cursor.fetchone()
        if not row:
            return jsonify({"success": False, "message": "No eres un vendedor"}), 403
        
        vendedor_id = row[0]
        
        cursor.execute("""
            SELECT 'P' || LPAD(NVL(MAX(TO_NUMBER(SUBSTR(id_producto,2))), 0) + 1, 4, '0')
            FROM Producto
        """)
        nuevo_id = cursor.fetchone()[0]
        
        cursor.execute("""
            INSERT INTO Producto (
                id_producto, id_vendedor, id_categoria, nombre, precio, 
                stock, descripcion, imagen_url, fecha_publicacion, estado_producto, tipo_producto
            ) VALUES (
                :1, :2, :3, :4, :5, :6, :7, :8, SYSDATE, 'ACTIVO', :9
            )
        """, [nuevo_id, vendedor_id, id_categoria, nombre, precio, stock, descripcion, imagen_url, tipo_producto])
        
        if tipo_producto == "FISICO":
            cursor.execute("""
                SELECT 'CF' || LPAD(NVL(MAX(TO_NUMBER(SUBSTR(id_cantidad_fisica,3))), 0) + 1, 4, '0')
                FROM Cantidad_fisica
            """)
            cf_id = cursor.fetchone()[0]
            cursor.execute("""
                INSERT INTO Cantidad_fisica (id_cantidad_fisica, id_producto, ensamblaje)
                VALUES (:1, :2, 'Ensamble México')
            """, [cf_id, nuevo_id])
        
        elif tipo_producto == "DIGITAL":
            cursor.execute("""
                SELECT 'CD' || LPAD(NVL(MAX(TO_NUMBER(SUBSTR(id_cantidad_digital,3))), 0) + 1, 4, '0')
                FROM Cantidad_digital
            """)
            cd_id = cursor.fetchone()[0]
            cursor.execute("""
                INSERT INTO Cantidad_digital (id_cantidad_digital, id_producto, formato)
                VALUES (:1, :2, 'PDF')
            """, [cd_id, nuevo_id])
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({
            "success": True,
            "message": f"✅ Producto '{nombre}' creado exitosamente",
            "producto_id": nuevo_id
        })
        
    except Exception as e:
        conn.rollback()
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/producto/<producto_id>", methods=["PUT"])
def actualizar_producto(producto_id):
    if "user_id" not in session:
        return jsonify({"success": False, "message": "No has iniciado sesión"}), 401
    
    data = request.json
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión"}), 500
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT p.id_vendedor, v.id_usuario
            FROM Producto p
            JOIN Vendedor v ON p.id_vendedor = v.id_vendedor
            WHERE p.id_producto = :1
        """, [producto_id])
        row = cursor.fetchone()
        
        if not row:
            return jsonify({"success": False, "message": "Producto no encontrado"}), 404
        
        if row[1] != session["user_id"]:
            return jsonify({"success": False, "message": "No tienes permiso para editar este producto"}), 403
        
        updates = []
        params = []
        
        if "nombre" in data:
            updates.append("nombre = :nombre")
            params.append(data["nombre"])
        if "precio" in data:
            updates.append("precio = :precio")
            params.append(data["precio"])
        if "stock" in data:
            updates.append("stock = :stock")
            params.append(data["stock"])
        if "descripcion" in data:
            updates.append("descripcion = :descripcion")
            params.append(data["descripcion"])
        if "id_categoria" in data:
            updates.append("id_categoria = :id_categoria")
            params.append(data["id_categoria"])
        if "imagen_url" in data:
            updates.append("imagen_url = :imagen_url")
            params.append(data["imagen_url"])
        
        if updates:
            params.append(producto_id)
            placeholders = [f"{up.split()[0]} = :{up.split()[0]}" for up in updates]
            query = f"UPDATE Producto SET {', '.join(placeholders)} WHERE id_producto = :id"
            param_dict = {up.split()[0]: val for up, val in zip(updates, params[:-1])}
            param_dict["id"] = params[-1]
            cursor.execute(query, param_dict)
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({"success": True, "message": "Producto actualizado correctamente"})
        
    except Exception as e:
        conn.rollback()
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/producto/<producto_id>/estado", methods=["PUT"])
def cambiar_estado_producto(producto_id):
    if "user_id" not in session:
        return jsonify({"success": False, "message": "No has iniciado sesión"}), 401
    
    data = request.json
    nuevo_estado = data.get("estado")
    
    if nuevo_estado not in ["ACTIVO", "INACTIVO"]:
        return jsonify({"success": False, "message": "Estado inválido"}), 400
    
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión"}), 500
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("""
            SELECT v.id_usuario
            FROM Producto p
            JOIN Vendedor v ON p.id_vendedor = v.id_vendedor
            WHERE p.id_producto = :1
        """, [producto_id])
        row = cursor.fetchone()
        
        if not row or row[0] != session["user_id"]:
            return jsonify({"success": False, "message": "No tienes permiso"}), 403
        
        cursor.execute("UPDATE Producto SET estado_producto = :1 WHERE id_producto = :2", 
                       [nuevo_estado, producto_id])
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({"success": True, "message": f"Producto {nuevo_estado.lower()} correctamente"})
        
    except Exception as e:
        conn.rollback()
        return jsonify({"success": False, "message": str(e)}), 500

# ============================================================
# ENDPOINTS PARA PERFIL Y CONVERSIÓN A VENDEDOR
# ============================================================

@app.route("/api/usuario/<user_id>", methods=["GET"])
def get_usuario(user_id):
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión"}), 500
    
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id_usuario, nombre, correo, telefono, tipo_usuario, estado_usuario, TO_CHAR(fecha_registro, 'DD/MM/YYYY')
            FROM Usuario
            WHERE id_usuario = :1
        """, [user_id])
        
        row = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if row:
            return jsonify({
                "success": True,
                "usuario": {
                    "id": row[0],
                    "nombre": row[1],
                    "correo": row[2],
                    "telefono": row[3],
                    "tipo_usuario": row[4],
                    "estado_usuario": row[5],
                    "fecha_registro": row[6]
                }
            })
        else:
            return jsonify({"success": False, "message": "Usuario no encontrado"}), 404
            
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/convertir_vendedor", methods=["POST"])
def convertir_vendedor():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "No has iniciado sesión"}), 401
    
    data = request.json
    nombre_tienda = data.get("nombre_tienda")
    descripcion_tienda = data.get("descripcion_tienda", "")
    
    if not nombre_tienda:
        return jsonify({"success": False, "message": "El nombre de la tienda es obligatorio"}), 400
    
    user_id = session["user_id"]
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión"}), 500
    
    try:
        cursor = conn.cursor()
        
        cursor.execute("SELECT tipo_usuario FROM Usuario WHERE id_usuario = :1", [user_id])
        row = cursor.fetchone()
        if row and row[0] == "VENDEDOR":
            return jsonify({"success": False, "message": "Ya eres vendedor"}), 400
        
        cursor.execute("""
            SELECT 'V' || LPAD(NVL(MAX(TO_NUMBER(SUBSTR(id_vendedor,2))), 0) + 1, 4, '0')
            FROM Vendedor
        """)
        vendedor_id = cursor.fetchone()[0]
        
        cursor.execute("""
            INSERT INTO Vendedor (id_vendedor, id_usuario, nombre_tienda, descripcion_tienda, calificacion, fecha_inicio)
            VALUES (:1, :2, :3, :4, 5.0, SYSDATE)
        """, [vendedor_id, user_id, nombre_tienda, descripcion_tienda])
        
        cursor.execute("UPDATE Usuario SET tipo_usuario = 'VENDEDOR' WHERE id_usuario = :1", [user_id])
        
        conn.commit()
        cursor.close()
        conn.close()
        
        session["tipo_usuario"] = "VENDEDOR"
        
        return jsonify({
            "success": True,
            "message": f"✅ ¡Felicidades! Ahora eres vendedor. Tu tienda '{nombre_tienda}' ha sido creada.",
            "vendedor_id": vendedor_id
        })
        
    except Exception as e:
        conn.rollback()
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/datos_vendedor", methods=["GET"])
def datos_vendedor():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "No has iniciado sesión"}), 401
    
    user_id = session["user_id"]
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión"}), 500
    
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT v.nombre_tienda, v.descripcion_tienda, v.calificacion, TO_CHAR(v.fecha_inicio, 'DD/MM/YYYY'), u.tipo_usuario
            FROM Vendedor v
            RIGHT JOIN Usuario u ON v.id_usuario = u.id_usuario
            WHERE u.id_usuario = :1
        """, [user_id])
        
        row = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if row and row[4] == "VENDEDOR":
            return jsonify({
                "success": True,
                "es_vendedor": True,
                "nombre_tienda": row[0] if row[0] else "Sin nombre",
                "descripcion_tienda": row[1] if row[1] else "Sin descripción",
                "calificacion": float(row[2]) if row[2] else 5.0,
                "fecha_inicio": row[3] if row[3] else "No disponible"
            })
        else:
            return jsonify({"success": True, "es_vendedor": False})
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/usuarios/compradores", methods=["GET"])
def get_compradores():
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión"}), 500
    
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT u.id_usuario, u.nombre, u.correo, c.direccion_envio
            FROM Usuario u
            JOIN Comprador c ON u.id_usuario = c.id_usuario
            WHERE ROWNUM <= 10
        """)
        
        compradores = []
        for row in cursor:
            compradores.append({
                "id": row[0],
                "nombre": row[1],
                "correo": row[2],
                "direccion": row[3]
            })
        
        cursor.close()
        conn.close()
        return jsonify({"success": True, "compradores": compradores})
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/verificar", methods=["GET"])
def check_session():
    if "user_id" in session:
        return jsonify({
            "logged_in": True,
            "user": {
                "id": session["user_id"],
                "nombre": session["nombre"],
                "tipo": session["tipo_usuario"]
            }
        })
    return jsonify({"logged_in": False})

@app.route("/api/logout", methods=["POST"])
def logout():
    session.clear()
    return jsonify({"success": True})

@app.route("/api/ultimo_usuario", methods=["GET"])
def ultimo_usuario():
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión"}), 500
    
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT id_usuario, nombre, correo, fecha_registro
            FROM Usuario
            WHERE tipo_usuario = 'COMPRADOR'
            ORDER BY fecha_registro DESC
            FETCH FIRST 5 ROWS ONLY
        """)
        
        usuarios = []
        for row in cursor:
            usuarios.append({
                "id": row[0],
                "nombre": row[1],
                "correo": row[2],
                "fecha": str(row[3])
            })
        
        cursor.close()
        conn.close()
        return jsonify({"success": True, "usuarios": usuarios})
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
    
@app.route("/api/productos", methods=["GET"])
def get_productos():
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión"}), 500
    
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                p.id_producto,
                p.nombre,
                p.precio,
                p.stock,
                p.descripcion,
                p.estado_producto,
                p.tipo_producto,
                v.nombre_tienda,
                c.nombre_categoria,
                p.imagen_url
            FROM Producto p
            JOIN Vendedor v ON p.id_vendedor = v.id_vendedor
            JOIN Categoria c ON p.id_categoria = c.id_categoria
            WHERE p.estado_producto = 'ACTIVO'
              AND p.stock > 0
            ORDER BY p.fecha_publicacion DESC
            FETCH FIRST 50 ROWS ONLY
        """)
        
        productos = []
        for row in cursor:
            productos.append({
                "id": row[0],
                "nombre": row[1],
                "precio": float(row[2]),
                "stock": row[3],
                "descripcion": row[4] or "",
                "estado": row[5],
                "tipo": row[6],
                "tienda": row[7],
                "categoria": row[8],
                "imagen_url": row[9] if row[9] else None
            })
        
        cursor.close()
        conn.close()
        
        return jsonify({"success": True, "productos": productos})
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/productos/<producto_id>", methods=["GET"])
def get_producto(producto_id):
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión"}), 500
    
    try:
        cursor = conn.cursor()
        cursor.execute("""
            SELECT 
                p.id_producto,
                p.nombre,
                p.precio,
                p.stock,
                p.descripcion,
                p.estado_producto,
                p.tipo_producto,
                v.nombre_tienda,
                c.nombre_categoria,
                p.imagen_url
            FROM Producto p
            JOIN Vendedor v ON p.id_vendedor = v.id_vendedor
            JOIN Categoria c ON p.id_categoria = c.id_categoria
            WHERE p.id_producto = :1
        """, [producto_id])
        
        row = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if row:
            return jsonify({
                "success": True,
                "producto": {
                    "id": row[0],
                    "nombre": row[1],
                    "precio": float(row[2]),
                    "stock": row[3],
                    "descripcion": row[4] or "",
                    "estado": row[5],
                    "tipo": row[6],
                    "tienda": row[7],
                    "categoria": row[8],
                    "imagen_url": row[9] if row[9] else None
                }
            })
        else:
            return jsonify({"success": False, "message": "Producto no encontrado"}), 404
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

# ============================================================
# ENDPOINT PARA FINALIZAR PEDIDO
# ============================================================

@app.route("/api/finalizar_pedido", methods=["POST"])
def finalizar_pedido():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "No has iniciado sesión"}), 401
    
    data = request.json
    metodo_pago = data.get("metodo_pago")
    
    if not metodo_pago:
        return jsonify({"success": False, "message": "Selecciona un método de pago"}), 400
    
    user_id = session["user_id"]
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión"}), 500
    
    try:
        cursor = conn.cursor()
        
        # 1. Obtener el carrito del usuario
        cursor.execute("SELECT id_carrito FROM Carrito WHERE id_usuario = :1", [user_id])
        row = cursor.fetchone()
        
        if not row:
            return jsonify({"success": False, "message": "No tienes un carrito activo"}), 400
        
        carrito_id = row[0]
        
        # 2. Obtener productos del carrito
        cursor.execute("""
            SELECT 
                cd.id_producto,
                cd.cantidad,
                p.precio,
                p.nombre
            FROM Carrito_Detalle cd
            JOIN Producto p ON cd.id_producto = p.id_producto
            WHERE cd.id_carrito = :1
        """, [carrito_id])
        
        productos_carrito = cursor.fetchall()
        
        if not productos_carrito:
            return jsonify({"success": False, "message": "Tu carrito está vacío"}), 400
        
        # 3. Calcular total
        total = 0
        for producto in productos_carrito:
            total += producto[2] * producto[1]
        
        # 4. Obtener el id_comprador
        cursor.execute("SELECT id_comprador FROM Comprador WHERE id_usuario = :1", [user_id])
        comprador_row = cursor.fetchone()
        
        if not comprador_row:
            return jsonify({"success": False, "message": "No eres un comprador registrado"}), 400
        
        id_comprador = comprador_row[0]
        
        # 5. Generar nuevo ID para el pedido
        cursor.execute("""
            SELECT 'PD' || LPAD(NVL(MAX(TO_NUMBER(SUBSTR(id_pedido,3))), 0) + 1, 6, '0')
            FROM Pedido
        """)
        nuevo_id_pedido = cursor.fetchone()[0]
        
        # 6. Insertar en Pedido
        cursor.execute("""
            INSERT INTO Pedido (id_pedido, id_comprador, fecha_pedido, total, estado_pedido, metodo_pago)
            VALUES (:1, :2, SYSDATE, :3, 'PENDIENTE', :4)
        """, [nuevo_id_pedido, id_comprador, total, metodo_pago])
        
        # 7. Insertar en Detalle_Pedido
        for producto in productos_carrito:
            producto_id = producto[0]
            cantidad = producto[1]
            precio_unitario = producto[2]
            subtotal = cantidad * precio_unitario
            
            cursor.execute("""
                SELECT 'DP' || LPAD(NVL(MAX(TO_NUMBER(SUBSTR(id_detalle,3))), 0) + 1, 6, '0')
                FROM Detalle_pedido
            """)
            nuevo_id_detalle = cursor.fetchone()[0]
            
            cursor.execute("""
                INSERT INTO Detalle_pedido (id_detalle, id_pedido, id_producto, cantidad, precio_unitario, subtotal)
                VALUES (:1, :2, :3, :4, :5, :6)
            """, [nuevo_id_detalle, nuevo_id_pedido, producto_id, cantidad, precio_unitario, subtotal])
        
        # 8. Vaciar el carrito
        cursor.execute("DELETE FROM Carrito_Detalle WHERE id_carrito = :1", [carrito_id])
        
        conn.commit()
        cursor.close()
        conn.close()
        
        return jsonify({
            "success": True,
            "message": f"✅ Pedido creado exitosamente",
            "pedido_id": nuevo_id_pedido,
            "total": total,
            "fecha": datetime.now().strftime("%d/%m/%Y %H:%M")
        })
        
    except Exception as e:
        conn.rollback()
        return jsonify({"success": False, "message": str(e)}), 500

# ============================================================
# ENDPOINT PARA HISTORIAL DE PEDIDOS
# ============================================================

@app.route("/api/mis_pedidos", methods=["GET"])
def mis_pedidos():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "No has iniciado sesión"}), 401
    
    user_id = session["user_id"]
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión"}), 500
    
    try:
        cursor = conn.cursor()
        
        # Obtener el id_comprador
        cursor.execute("SELECT id_comprador FROM Comprador WHERE id_usuario = :1", [user_id])
        row = cursor.fetchone()
        
        if not row:
            return jsonify({"success": True, "pedidos": []})
        
        id_comprador = row[0]
        
        # Obtener todos los pedidos del comprador
        cursor.execute("""
            SELECT 
                p.id_pedido,
                p.fecha_pedido,
                p.total,
                p.estado_pedido,
                p.metodo_pago
            FROM Pedido p
            WHERE p.id_comprador = :1
            ORDER BY p.fecha_pedido DESC
        """, [id_comprador])
        
        pedidos = []
        for row in cursor:
            pedido = {
                "id": row[0],
                "fecha": str(row[1]),
                "total": float(row[2]),
                "estado": row[3],
                "metodo_pago": row[4],
                "productos": []
            }
            
            # Obtener los productos de cada pedido
            cursor2 = conn.cursor()
            cursor2.execute("""
                SELECT 
                    dp.id_producto,
                    p.nombre,
                    dp.cantidad,
                    dp.precio_unitario,
                    dp.subtotal,
                    v.nombre_tienda
                FROM Detalle_pedido dp
                JOIN Producto p ON dp.id_producto = p.id_producto
                JOIN Vendedor v ON p.id_vendedor = v.id_vendedor
                WHERE dp.id_pedido = :1
            """, [pedido["id"]])
            
            for row2 in cursor2:
                pedido["productos"].append({
                    "producto_id": row2[0],
                    "nombre": row2[1],
                    "cantidad": row2[2],
                    "precio": float(row2[3]),
                    "subtotal": float(row2[4]),
                    "tienda": row2[5]
                })
            
            cursor2.close()
            pedidos.append(pedido)
        
        cursor.close()
        conn.close()
        
        return jsonify({"success": True, "pedidos": pedidos})
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

# ============================================================
# ENDPOINTS PARA DEVOLUCIONES
# ============================================================

@app.route("/api/solicitar_devolucion", methods=["POST"])
def solicitar_devolucion():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "No has iniciado sesión"}), 401
    
    data = request.json
    pedido_id = data.get("pedido_id")
    motivo = data.get("motivo")
    
    if not pedido_id or not motivo:
        return jsonify({"success": False, "message": "Pedido y motivo son requeridos"}), 400
    
    # Validar motivo
    motivos_validos = ["PRODUCTO_DEFECTUOSO", "PRODUCTO_INCORRECTO", "INSATISFACCION"]
    if motivo not in motivos_validos:
        return jsonify({"success": False, "message": "Motivo no válido"}), 400
    
    user_id = session["user_id"]
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión"}), 500
    
    try:
        cursor = conn.cursor()
        
        # Verificar que el pedido existe y pertenece al usuario
        cursor.execute("""
            SELECT p.id_pedido, p.estado_pedido, c.id_comprador
            FROM Pedido p
            JOIN Comprador c ON p.id_comprador = c.id_comprador
            WHERE p.id_pedido = :1 AND c.id_usuario = :2
        """, [pedido_id, user_id])
        
        row = cursor.fetchone()
        
        if not row:
            return jsonify({"success": False, "message": "Pedido no encontrado"}), 404
        
        pedido_id_db, estado_pedido, id_comprador = row
        
        # Solo se puede devolver pedidos ENTREGADOS
        if estado_pedido != "ENTREGADO":
            return jsonify({"success": False, "message": "Solo se pueden devolver pedidos entregados"}), 400
        
        # Verificar si ya existe una devolución para este pedido
        cursor.execute("SELECT COUNT(*) FROM Devolucion WHERE id_pedido = :1", [pedido_id])
        if cursor.fetchone()[0] > 0:
            return jsonify({"success": False, "message": "Ya existe una solicitud de devolución para este pedido"}), 400
        
        # Generar nuevo ID para la devolución
        cursor.execute("""
            SELECT 'DV' || LPAD(NVL(MAX(TO_NUMBER(SUBSTR(id_devolucion,3))), 0) + 1, 6, '0')
            FROM Devolucion
        """)
        nuevo_id = cursor.fetchone()[0]
        
        # Insertar devolución
        cursor.execute("""
            INSERT INTO Devolucion (id_devolucion, id_pedido, motivo, estado_devolucion, fecha_solicitud)
            VALUES (:1, :2, :3, 'PENDIENTE', SYSDATE)
        """, [nuevo_id, pedido_id, motivo])
        
        conn.commit()
        cursor.close()
        conn.close()
        
        # Obtener nombre del motivo para mostrar
        nombres_motivos = {
            "PRODUCTO_DEFECTUOSO": "Producto defectuoso",
            "PRODUCTO_INCORRECTO": "Producto incorrecto",
            "INSATISFACCION": "Insatisfacción"
        }
        
        return jsonify({
            "success": True,
            "message": f"✅ Solicitud de devolución creada. Tu folio es: {nuevo_id}",
            "devolucion_id": nuevo_id,
            "motivo_nombre": nombres_motivos.get(motivo, motivo)
        })
        
    except Exception as e:
        conn.rollback()
        return jsonify({"success": False, "message": str(e)}), 500

@app.route("/api/mis_devoluciones", methods=["GET"])
def mis_devoluciones():
    if "user_id" not in session:
        return jsonify({"success": False, "message": "No has iniciado sesión"}), 401
    
    user_id = session["user_id"]
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión"}), 500
    
    try:
        cursor = conn.cursor()
        
        # Obtener todas las devoluciones del usuario
        cursor.execute("""
            SELECT 
                d.id_devolucion,
                d.id_pedido,
                d.motivo,
                d.estado_devolucion,
                TO_CHAR(d.fecha_solicitud, 'DD/MM/YYYY HH24:MI:SS') as fecha_solicitud,
                TO_CHAR(d.fecha_respuesta, 'DD/MM/YYYY HH24:MI:SS') as fecha_respuesta,
                p.total
            FROM Devolucion d
            JOIN Pedido p ON d.id_pedido = p.id_pedido
            JOIN Comprador c ON p.id_comprador = c.id_comprador
            WHERE c.id_usuario = :1
            ORDER BY d.fecha_solicitud DESC
        """, [user_id])
        
        devoluciones = []
        for row in cursor:
            devoluciones.append({
                "id": row[0],
                "pedido_id": row[1],
                "motivo": row[2],
                "estado": row[3],
                "fecha_solicitud": row[4],
                "fecha_respuesta": row[5] if row[5] else "Pendiente",
                "total": float(row[6])
            })
        
        cursor.close()
        conn.close()
        
        return jsonify({"success": True, "devoluciones": devoluciones})
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500
    
    
    # ============================================================
# ENDPOINT PARA RECUPERAR ID Y CONTRASEÑA
# ============================================================

@app.route("/api/recuperar_datos", methods=["POST"])
def recuperar_datos():
    data = request.json
    correo = data.get("correo")
    
    if not correo:
        return jsonify({"success": False, "message": "Correo requerido"}), 400
    
    conn = get_db_connection()
    if not conn:
        return jsonify({"success": False, "message": "Error de conexión"}), 500
    
    try:
        cursor = conn.cursor()
        
        # Buscar usuario por correo
        cursor.execute("""
            SELECT id_usuario, nombre, contrasena, tipo_usuario
            FROM Usuario
            WHERE correo = :1
        """, [correo])
        
        row = cursor.fetchone()
        cursor.close()
        conn.close()
        
        if not row:
            return jsonify({"success": False, "message": "No existe una cuenta con ese correo"}), 404
        
        user_id, nombre, contrasena, tipo_usuario = row
        
        # Enviar correo con los datos
        try:
            mensaje = MIMEMultipart()
            mensaje['From'] = EMAIL_CONFIG["email"]
            mensaje['To'] = correo
            mensaje['Subject'] = "🔐 Tus datos de acceso - ShopSystem"
            
            cuerpo = f"""
            <html>
            <body style="font-family: Arial, sans-serif; background-color: #0a0e1a; padding: 20px;">
                <div style="max-width: 500px; margin: 0 auto; background: #1a2a3a; border-radius: 20px; padding: 30px; border: 1px solid #00ffcc;">
                    <h1 style="color: #00ffcc; text-align: center;">⚡ ShopSystem</h1>
                    <h2 style="color: white; text-align: center;">¡Hola {nombre}!</h2>
                    <p style="color: #ccc; text-align: center;">Solicitaste recuperar tus datos de acceso.</p>
                    
                    <div style="background: #0a0e1a; padding: 15px; border-radius: 10px; margin: 20px 0;">
                        <p style="color: #00ffcc; margin: 5px 0;"><strong>🔑 TUS DATOS DE ACCESO:</strong></p>
                        <p style="color: white; margin: 5px 0;">ID de usuario: <strong style="color: #00ffcc;">{user_id}</strong></p>
                        <p style="color: white; margin: 5px 0;">Contraseña: <strong style="color: #00ffcc;">{contrasena}</strong></p>
                        <p style="color: #888; font-size: 12px; margin-top: 10px;">⚠️ Guarda esta información en un lugar seguro.</p>
                    </div>
                    
                    <p style="color: #888; text-align: center; font-size: 12px;">Si no solicitaste este correo, ignóralo.</p>
                    <hr style="border-color: #2a3a4a;">
                    <p style="color: #666; text-align: center; font-size: 12px;">ShopSystem - Tecnología a tu alcance</p>
                </div>
            </body>
            </html>
            """
            
            mensaje.attach(MIMEText(cuerpo, 'html'))
            
            with smtplib.SMTP_SSL(EMAIL_CONFIG["smtp_server"], EMAIL_CONFIG["smtp_port"]) as server:
                server.login(EMAIL_CONFIG["email"], EMAIL_CONFIG["password"])
                server.send_message(mensaje)
            
            print(f"✅ Datos enviados a {correo}")
            return jsonify({
                "success": True,
                "message": f"Se han enviado tus datos al correo {correo}"
            })
            
        except Exception as e:
            print(f"❌ Error al enviar correo: {e}")
            return jsonify({"success": False, "message": "Error al enviar el correo"}), 500
        
    except Exception as e:
        return jsonify({"success": False, "message": str(e)}), 500

if __name__ == "__main__":
    app.run(debug=True, port=5000)