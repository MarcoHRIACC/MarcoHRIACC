import os
import random
import time
import turtle

# --- Configuración inicial de la ventana ---
pantalla = turtle.Screen()
pantalla.title("Super Car Race — Interfaz Moderna | Desarrollado con Vibe Coding — Marco HR")
pantalla.bgcolor("#14171f")
pantalla.setup(width=840, height=660)
pantalla.tracer(0)

try:
    pantalla.getcanvas().focus_set()
except Exception:
    pass

# --- Paleta moderna ---
COLOR_PAVIMENTO = "#1e232d"
COLOR_BORDE = "#e11d48"
COLOR_CARRIL = "#3b4252"
COLOR_HUD_BG = "#0f1218"
COLOR_ACENTO = "#38bdf8"
COLOR_TEXTO = "#f8fafc"
COLOR_MUTED = "#94a3b8"
COLOR_AUTO_JUGADOR = "#38bdf8"
COLOR_RIVALES = ["#f43f5e", "#f59e0b", "#a855f7", "#10b981", "#fb7185"]

# --- Límites jugables de la pista ---
PISTA_IZQ = -350
PISTA_DER = 350
PISTA_SUP = 235
PISTA_INF = -265
META_Y = 185

# --- Diseño geométrico del auto ---
diseno_auto = (
    (-10, -20), (-12, -20), (-12, -15), (-10, -15),
    (-10, -5),  (-12, -5),  (-12, 0),   (-10, 0),
    (-10, 20),  (10, 20),
    (10, 0),    (12, 0),    (12, -5),   (10, -5),
    (10, -15),  (12, -15),  (12, -20),  (10, -20),
    (10, -25),  (-10, -25),
)
pantalla.register_shape("auto_real", diseno_auto)

# --- Dibujo estático de pista, HUD y pie de página ---
escenario = turtle.Turtle()
escenario.speed(0)
escenario.hideturtle()
escenario.penup()


def dibujar_rectangulo(t, x, y, ancho, alto, color_relleno, color_borde=None, grosor=1):
    t.goto(x, y)
    t.setheading(0)
    if color_borde:
        t.pencolor(color_borde)
        t.pensize(grosor)
    else:
        t.pencolor(color_relleno)
        t.pensize(1)
    t.fillcolor(color_relleno)
    t.pendown()
    t.begin_fill()
    for _ in range(2):
        t.forward(ancho)
        t.left(90)
        t.forward(alto)
        t.left(90)
    t.end_fill()
    t.penup()


def construir_escenario():
    escenario.clear()

    # Barra superior HUD
    dibujar_rectangulo(escenario, -420, 250, 840, 80, COLOR_HUD_BG, "#273043", 2)

    # Pie de página
    dibujar_rectangulo(escenario, -420, -330, 840, 40, COLOR_HUD_BG, "#273043", 1)

    # Pavimento principal de la pista
    dibujar_rectangulo(
        escenario,
        PISTA_IZQ,
        PISTA_INF,
        PISTA_DER - PISTA_IZQ,
        PISTA_SUP - PISTA_INF,
        COLOR_PAVIMENTO,
    )

    # Bordes laterales
    dibujar_rectangulo(escenario, PISTA_IZQ - 10, PISTA_INF, 10, PISTA_SUP - PISTA_INF, COLOR_BORDE)
    dibujar_rectangulo(escenario, PISTA_DER, PISTA_INF, 10, PISTA_SUP - PISTA_INF, COLOR_BORDE)

    # Líneas divisorias de 4 carriles
    ancho_carril = (PISTA_DER - PISTA_IZQ) / 4
    escenario.pencolor(COLOR_CARRIL)
    escenario.pensize(2)
    for c in range(1, 4):
        x_linea = PISTA_IZQ + c * ancho_carril
        y_actual = PISTA_INF + 12
        while y_actual < META_Y - 12:
            escenario.goto(x_linea, y_actual)
            escenario.pendown()
            escenario.goto(x_linea, min(y_actual + 22, META_Y - 12))
            escenario.penup()
            y_actual += 42

    # Línea de meta a cuadros
    cuadro = 14
    x_meta = PISTA_IZQ
    while x_meta < PISTA_DER:
        for f in range(2):
            es_claro = ((int((x_meta - PISTA_IZQ) // cuadro) + f) % 2) == 0
            color_cuadro = "#f8fafc" if es_claro else "#0f172a"
            dibujar_rectangulo(
                escenario,
                x_meta,
                META_Y + (1 - f) * cuadro,
                min(cuadro, PISTA_DER - x_meta),
                cuadro,
                color_cuadro,
            )
        x_meta += cuadro

    escenario.pencolor(COLOR_ACENTO)
    escenario.goto(PISTA_DER - 52, META_Y + 30)
    escenario.write("META", align="left", font=("Segoe UI", 9, "bold"))

    # Pie fijo solicitado
    escenario.pencolor(COLOR_MUTED)
    escenario.goto(0, -317)
    escenario.write(
        "Desarrollado con Vibe Coding — Marco HR",
        align="center",
        font=("Segoe UI", 10, "bold"),
    )

    escenario.pencolor("#64748b")
    escenario.goto(0, -284)
    escenario.write(
        "Flechas: conducir  •  Espacio: reiniciar tras choque",
        align="center",
        font=("Segoe UI", 9, "normal"),
    )


construir_escenario()

# --- Estado del juego ---
puntos_vuelta = 0
tiempo_inicio = time.time()
tiempo_ultima_vuelta = time.time()
mejor_vuelta = None
juego_activo = False
en_conteo = False
ronda_id = 0
tiempo_final = time.time()
obstaculos = []

# --- Jugador ---
jugador = turtle.Turtle()
jugador.speed(0)
jugador.shape("auto_real")
jugador.color(COLOR_AUTO_JUGADOR)
jugador.penup()
jugador.goto(0, -210)
jugador.setheading(90)

# --- Marcador HUD ---
hud = turtle.Turtle()
hud.speed(0)
hud.hideturtle()
hud.penup()

# --- Cartel central de choque / reinicio / conteo ---
cartel = turtle.Turtle()
cartel.speed(0)
cartel.hideturtle()
cartel.penup()


def reproducir_sonido_choque():
    if os.name == "nt":
        import winsound
        try:
            winsound.Beep(520, 90)
            winsound.Beep(280, 180)
        except Exception:
            pass
    else:
        os.system('printf "\\a"')


def formatear_tiempo(segundos):
    segundos = max(0, int(segundos))
    mins = segundos // 60
    segs = segundos % 60
    return f"{mins:02d}:{segs:02d}" if mins > 0 else f"{segs}s"


def actualizar_hud():
    hud.clear()
    if en_conteo:
        transcurrido = 0
    elif juego_activo:
        transcurrido = time.time() - tiempo_inicio
    else:
        transcurrido = tiempo_final - tiempo_inicio

    mejor_txt = f"{mejor_vuelta:.1f}s" if mejor_vuelta is not None else "--"

    hud.pencolor(COLOR_ACENTO)
    hud.goto(-395, 290)
    hud.write("SUPER CAR RACE", align="left", font=("Segoe UI", 15, "bold"))

    hud.pencolor(COLOR_MUTED)
    hud.goto(-395, 265)
    hud.write("Módulo Carrera • Modo Pista", align="left", font=("Segoe UI", 9, "normal"))

    hud.pencolor(COLOR_TEXTO)
    hud.goto(-90, 282)
    hud.write(f"VUELTAS: {puntos_vuelta}", align="left", font=("Segoe UI", 12, "bold"))

    hud.goto(70, 282)
    hud.write(f"TIEMPO: {formatear_tiempo(transcurrido)}", align="left", font=("Segoe UI", 12, "bold"))

    hud.pencolor("#34d399")
    hud.goto(235, 282)
    hud.write(f"MEJOR VUELTA: {mejor_txt}", align="left", font=("Segoe UI", 12, "bold"))


# --- Controles ---
velocidad_jugador = 24


def mover_izquierda():
    if juego_activo and not en_conteo and jugador.xcor() > PISTA_IZQ + 22:
        jugador.setx(jugador.xcor() - velocidad_jugador)


def mover_derecha():
    if juego_activo and not en_conteo and jugador.xcor() < PISTA_DER - 22:
        jugador.setx(jugador.xcor() + velocidad_jugador)


def mover_arriba():
    if juego_activo and not en_conteo and jugador.ycor() < PISTA_SUP - 24:
        jugador.sety(jugador.ycor() + velocidad_jugador)


def mover_abajo():
    if juego_activo and not en_conteo and jugador.ycor() > PISTA_INF + 26:
        jugador.sety(jugador.ycor() - velocidad_jugador)


def crear_obstaculos():
    for obs in obstaculos:
        obs.hideturtle()
    obstaculos.clear()

    for idx in range(5):
        obs = turtle.Turtle()
        obs.speed(0)
        obs.shape("auto_real")
        obs.color(random.choice(COLOR_RIVALES))
        obs.penup()
        x_pos = random.randint(PISTA_IZQ + 28, PISTA_DER - 28)
        y_pos = random.randint(20, META_Y - 20) + idx * 35
        obs.goto(x_pos, min(y_pos, PISTA_SUP - 25))
        obs.setheading(270)
        obstaculos.append(obs)


def mostrar_conteo_visual(etiqueta):
    cartel.clear()
    dibujar_rectangulo(cartel, -130, -55, 260, 110, "#0f172a", COLOR_ACENTO, 3)
    cartel.pencolor(COLOR_ACENTO if etiqueta != "¡YA!" else "#34d399")
    cartel.goto(0, -24)
    cartel.write(etiqueta, align="center", font=("Segoe UI", 34, "bold"))
    pantalla.update()


def iniciar_conteo_123(token_ronda):
    global juego_activo, en_conteo, tiempo_inicio, tiempo_ultima_vuelta
    if token_ronda != ronda_id:
        return

    secuencia = ["3", "2", "1", "¡YA!"]

    def paso(indice):
        global juego_activo, en_conteo, tiempo_inicio, tiempo_ultima_vuelta
        if token_ronda != ronda_id:
            return

        if indice < len(secuencia):
            mostrar_conteo_visual(secuencia[indice])
            pantalla.ontimer(lambda: paso(indice + 1), 700)
        else:
            cartel.clear()
            en_conteo = False
            juego_activo = True
            tiempo_inicio = time.time()
            tiempo_ultima_vuelta = tiempo_inicio
            actualizar_hud()
            pantalla.update()
            bucle_principal(token_ronda)

    paso(0)


def preparar_nueva_carrera():
    global puntos_vuelta, tiempo_inicio, tiempo_ultima_vuelta, mejor_vuelta
    global juego_activo, en_conteo, ronda_id

    ronda_id += 1
    token_actual = ronda_id

    try:
        pantalla.getcanvas().focus_set()
    except Exception:
        pass
    pantalla.listen()

    cartel.clear()
    puntos_vuelta = 0
    mejor_vuelta = None
    ahora = time.time()
    tiempo_inicio = ahora
    tiempo_ultima_vuelta = ahora
    juego_activo = False
    en_conteo = True

    jugador.goto(0, -210)
    crear_obstaculos()
    actualizar_hud()
    pantalla.update()
    iniciar_conteo_123(token_actual)


def mostrar_cartel_choque():
    cartel.clear()
    dibujar_rectangulo(cartel, -230, -65, 460, 135, "#0f172a", COLOR_BORDE, 3)

    cartel.pencolor("#f43f5e")
    cartel.goto(0, 22)
    cartel.write("¡CHOQUE EN PISTA!", align="center", font=("Segoe UI", 20, "bold"))

    cartel.pencolor(COLOR_TEXTO)
    cartel.goto(0, -10)
    cartel.write(
        f"Vueltas completadas: {puntos_vuelta}",
        align="center",
        font=("Segoe UI", 12, "bold"),
    )

    cartel.pencolor(COLOR_ACENTO)
    cartel.goto(0, -42)
    cartel.write(
        "Presiona [ESPACIO] para correr de nuevo",
        align="center",
        font=("Segoe UI", 11, "normal"),
    )


def reiniciar_juego():
    if not juego_activo and not en_conteo:
        preparar_nueva_carrera()


pantalla.listen()
pantalla.onkeypress(mover_izquierda, "Left")
pantalla.onkeypress(mover_derecha, "Right")
pantalla.onkeypress(mover_arriba, "Up")
pantalla.onkeypress(mover_abajo, "Down")
pantalla.onkeypress(reiniciar_juego, "space")
pantalla.onkeypress(reiniciar_juego, "Space")


def bucle_principal(token_ronda):
    global juego_activo, puntos_vuelta, tiempo_final, tiempo_ultima_vuelta, mejor_vuelta
    if token_ronda != ronda_id or not juego_activo or en_conteo:
        return

    actualizar_hud()

    for obs in obstaculos:
        obs.sety(obs.ycor() - random.randint(4, 9))
        if obs.ycor() < PISTA_INF - 20:
            obs.goto(random.randint(PISTA_IZQ + 28, PISTA_DER - 28), PISTA_SUP - 25)
            obs.color(random.choice(COLOR_RIVALES))

        if jugador.distance(obs) < 29:
            juego_activo = False
            tiempo_final = time.time()
            actualizar_hud()
            pantalla.update()
            reproducir_sonido_choque()
            mostrar_cartel_choque()
            pantalla.update()
            return

    if jugador.ycor() >= META_Y:
        ahora = time.time()
        duracion_vuelta = ahora - tiempo_ultima_vuelta
        if mejor_vuelta is None or duracion_vuelta < mejor_vuelta:
            mejor_vuelta = duracion_vuelta
        tiempo_ultima_vuelta = ahora
        puntos_vuelta += 1
        jugador.sety(PISTA_INF + 30)

    pantalla.update()
    pantalla.ontimer(lambda: bucle_principal(token_ronda), 20)


preparar_nueva_carrera()
pantalla.mainloop()