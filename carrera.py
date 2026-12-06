import io
import math
import os
import random
import struct
import time
import tkinter as tk
import turtle
import wave

try:
    import pygame
    PYGAME_DISPONIBLE = True
except ImportError:
    PYGAME_DISPONIBLE = False

# --- Configuración inicial de la ventana ---
pantalla = turtle.Screen()
pantalla.title("Super Car Race v2.0 | Desarrollado con Vibe Coding — Marco HR")
pantalla.bgcolor("#14171f")
pantalla.setup(width=860, height=700)
pantalla.tracer(0)

canvas = pantalla.getcanvas()
root = canvas.winfo_toplevel()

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

# --- Motor de audio arcade (100% garantizado en Windows) ---
audio_engine = "OFF"
musica_silenciada = False
sonido_bgm = None
canal_bgm = None
ruta_wav_respaldo = os.path.join(os.path.dirname(os.path.abspath(__file__)), "musica_carrera.wav")


def _generar_wav_arcade_bytes():
    """Sintetiza un loop arcade de carreras (WAV 16-bit PCM) sin dependencias externas."""
    sample_rate = 22050
    # Notas en Hz (melodía rápida estilo retro racing)
    notas = [
        329.63, 392.00, 493.88, 659.25,
        587.33, 493.88, 440.00, 392.00,
        329.63, 392.00, 493.88, 587.33,
        659.25, 587.33, 493.88, 392.00,
    ]
    duracion_nota = 0.16
    muestras_por_nota = int(sample_rate * duracion_nota)
    pcm = bytearray()

    for freq in notas:
        for i in range(muestras_por_nota):
            t = i / sample_rate
            # Envolvente suave para evitar chasquidos
            env = min(1.0, i / 180.0) * min(1.0, (muestras_por_nota - i) / 250.0)
            # Mezcla de onda senoidal + armónico suave (estilo chiptune limpio)
            onda = (0.7 * math.sin(2.0 * math.pi * freq * t)) + (
                0.3 * math.sin(2.0 * math.pi * (freq * 2.0) * t)
            )
            muestra = int(onda * 0.28 * env * 32767)
            pcm += struct.pack("<h", muestra)

    wav_buffer = io.BytesIO()
    with wave.open(wav_buffer, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(bytes(pcm))
    return wav_buffer.getvalue()


def iniciar_audio():
    global audio_engine, sonido_bgm, canal_bgm
    wav_bytes = _generar_wav_arcade_bytes()

    # Intento 1: pygame.mixer.Sound (control preciso de volumen y pausa)
    if PYGAME_DISPONIBLE:
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
            sonido_bgm = pygame.mixer.Sound(io.BytesIO(wav_bytes))
            sonido_bgm.set_volume(0.55)
            canal_bgm = sonido_bgm.play(loops=-1)
            audio_engine = "PYGAME"
            print("[AUDIO OK] Reproduciendo música arcade con pygame.")
            return
        except Exception as exc:
            print(f"[AUDIO WARN] pygame falló ({exc}), intentando winsound...")

    # Intento 2: Respaldo nativo de Windows (winsound)
    if os.name == "nt":
        try:
            import winsound
            with open(ruta_wav_respaldo, "wb") as f:
                f.write(wav_bytes)
            winsound.PlaySound(
                ruta_wav_respaldo,
                winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP,
            )
            audio_engine = "WINSOUND"
            print("[AUDIO OK] Reproduciendo música arcade con winsound.")
            return
        except Exception as exc:
            print(f"[AUDIO ERROR] winsound falló: {exc}")

    audio_engine = "OFF"


def alternar_musica():
    global musica_silenciada
    if audio_engine == "OFF":
        return

    if audio_engine == "PYGAME" and canal_bgm is not None:
        if not musica_silenciada:
            canal_bgm.pause()
            musica_silenciada = True
        else:
            canal_bgm.unpause()
            musica_silenciada = False
    elif audio_engine == "WINSOUND" and os.name == "nt":
        import winsound
        if not musica_silenciada:
            winsound.PlaySound(None, winsound.SND_PURGE)
            musica_silenciada = True
        else:
            winsound.PlaySound(
                ruta_wav_respaldo,
                winsound.SND_FILENAME | winsound.SND_ASYNC | winsound.SND_LOOP,
            )
            musica_silenciada = False

    btn_musica.config(
        text="🔇 MÚSICA: OFF" if musica_silenciada else "🔊 MÚSICA: ON",
        bg="#334155" if musica_silenciada else "#0f766e",
    )
    canvas.focus_set()


# --- Barra superior nativa Tkinter (Siempre visible, incluso maximizado) ---
barra_superior = tk.Frame(root, bg="#0b0f17", padx=14, pady=8, highlightbackground="#273043", highlightthickness=1)
primer_hijo = root.winfo_children()[0] if root.winfo_children() else None
if primer_hijo and primer_hijo is not barra_superior:
    barra_superior.pack(side="top", fill="x", before=primer_hijo)
else:
    barra_superior.pack(side="top", fill="x")

tk.Label(
    barra_superior,
    text="🏎️ SUPER CAR RACE v2.0",
    font=("Segoe UI", 11, "bold"),
    bg="#0b0f17",
    fg=COLOR_ACENTO,
).pack(side="left")

btn_reiniciar = tk.Button(
    barra_superior,
    text="↻ REINICIAR (Espacio)",
    font=("Segoe UI", 10, "bold"),
    bg="#2563eb",
    fg="#ffffff",
    activebackground="#1d4ed8",
    activeforeground="#ffffff",
    relief="flat",
    padx=14,
    pady=4,
    cursor="hand2",
    takefocus=0,
    command=lambda: reiniciar_juego(),
)
btn_reiniciar.pack(side="right", padx=(8, 0))

btn_musica = tk.Button(
    barra_superior,
    text="🔊 MÚSICA: ON",
    font=("Segoe UI", 10, "bold"),
    bg="#0f766e",
    fg="#ffffff",
    activebackground="#115e59",
    activeforeground="#ffffff",
    relief="flat",
    padx=12,
    pady=4,
    cursor="hand2",
    takefocus=0,
    command=alternar_musica,
)
btn_musica.pack(side="right")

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

    # Barra HUD del canvas
    dibujar_rectangulo(escenario, -420, 250, 840, 75, COLOR_HUD_BG, "#273043", 2)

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

    # Pie fijo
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
        "Flechas: conducir  •  Espacio / Botón superior: reiniciar  •  M: música",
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

# --- Cartel central ---
cartel = turtle.Turtle()
cartel.speed(0)
cartel.hideturtle()
cartel.penup()


def reproducir_sonido_choque():
    if os.name == "nt":
        import winsound
        try:
            winsound.Beep(480, 80)
            winsound.Beep(240, 160)
        except Exception:
            pass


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

    hud.pencolor(COLOR_TEXTO)
    hud.goto(-340, 278)
    hud.write(f"VUELTAS: {puntos_vuelta}", align="left", font=("Segoe UI", 12, "bold"))

    hud.goto(-90, 278)
    hud.write(f"TIEMPO: {formatear_tiempo(transcurrido)}", align="left", font=("Segoe UI", 12, "bold"))

    hud.pencolor("#34d399")
    hud.goto(150, 278)
    hud.write(f"MEJOR VUELTA: {mejor_txt}", align="left", font=("Segoe UI", 12, "bold"))


# --- Controles ---
velocidad_jugador = 24


def mover_izquierda(event=None):
    if juego_activo and not en_conteo and jugador.xcor() > PISTA_IZQ + 22:
        jugador.setx(jugador.xcor() - velocidad_jugador)


def mover_derecha(event=None):
    if juego_activo and not en_conteo and jugador.xcor() < PISTA_DER - 22:
        jugador.setx(jugador.xcor() + velocidad_jugador)


def mover_arriba(event=None):
    if juego_activo and not en_conteo and jugador.ycor() < PISTA_SUP - 24:
        jugador.sety(jugador.ycor() + velocidad_jugador)


def mover_abajo(event=None):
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
            pantalla.ontimer(lambda: paso(indice + 1), 650)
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
        root.focus_force()
        canvas.focus_set()
    except Exception:
        pass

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
        "Pulsa [ESPACIO] o [↻ REINICIAR] arriba",
        align="center",
        font=("Segoe UI", 11, "bold"),
    )


def reiniciar_juego(event=None):
    preparar_nueva_carrera()


def al_cerrar():
    if audio_engine == "PYGAME":
        try:
            pygame.mixer.quit()
        except Exception:
            pass
    elif audio_engine == "WINSOUND" and os.name == "nt":
        try:
            import winsound
            winsound.PlaySound(None, winsound.SND_PURGE)
        except Exception:
            pass
    root.destroy()


# --- Vinculación global de teclado (a prueba de pérdida de foco) ---
root.bind_all("<Left>", mover_izquierda)
root.bind_all("<Right>", mover_derecha)
root.bind_all("<Up>", mover_arriba)
root.bind_all("<Down>", mover_abajo)
root.bind_all("<space>", reiniciar_juego)
root.bind_all("<KeyPress-m>", lambda e: alternar_musica())
root.bind_all("<KeyPress-M>", lambda e: alternar_musica())
root.protocol("WM_DELETE_WINDOW", al_cerrar)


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


print("[OK] Iniciando Super Car Race v2.0...")
iniciar_audio()
preparar_nueva_carrera()
pantalla.mainloop()
