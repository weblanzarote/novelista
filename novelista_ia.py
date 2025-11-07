import os
import time
from openai import OpenAI
import textwrap
from dotenv import load_dotenv
import re # Importamos la librería de expresiones regulares

load_dotenv()

# --- CONFIGURACIÓN ---
# Pega aquí tu idea. Sé tan breve o detallado como quieras.
IDEA_ORIGINAL = "Vega, científica de datos, crea un modelo que predice rupturas amorosas a partir de señales digitales. El prototipo pronostica que su propia relación terminará en 90 días. Ella intenta 'optimizar' el amor para refutar al algoritmo, empeorándolo todo. Entre dilemas éticos, presiones de la startup y nuevas conexiones, debe elegir entre confiar en el modelo, en su intuición o aceptar que el amor no es optimizable. Comedia dramática contemporánea con final abierto y luminoso."

# Modelos a utilizar (estrategia Híbrido-Mini)
MODELO_ARQUITECTO = "gpt-5"  # Para estructura, sinopsis, biblia, esquema, resúmenes
MODELO_ESCRITOR = "gpt-5"   # Para escribir la prosa de los capítulos

# Parámetros de la novela
NUM_CAPITULOS = 100
PALABRAS_POR_CAPITULO_APROX = 1000
IDIOMA = "Español"
DIRECTORIO_NOVELA = "7_AMORPREVISIBLE"

# Indica cuántos capítulos escribir en esta ejecución.
# 0 = Escribir todos los capítulos que falten hasta completar NUM_CAPITULOS.
# Cualquier otro número > 0 = Escribir solo esa cantidad de capítulos a partir del último no escrito.
CAPITULOS_A_ESCRIBIR = 1

# --- FIN DE LA CONFIGURACIÓN ---

if not IDEA_ORIGINAL or "aquí va el tema" in IDEA_ORIGINAL.lower():
    print("⚠️ IDEA_ORIGINAL está vacío o por defecto. Edita la idea en el encabezado.")

# Configuración del cliente de OpenAI
try:
    client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))
except TypeError:
    print("Error: La variable de entorno OPENAI_API_KEY no está configurada.")
    exit()

def llamar_a_openai(prompt, modelo, temperatura=1.0):
    """Función centralizada para llamar a la API de OpenAI con reintentos."""
    print(f"Llamando al modelo {modelo}...")
    intentos = 3
    for i in range(intentos):
        try:
            response = client.chat.completions.create(
                model=modelo,
                messages=[{"role": "user", "content": prompt}],
                temperature=temperatura,
            )
            time.sleep(2)
            return response.choices[0].message.content.strip()
        except Exception as e:
            print(f"Intento {i+1}/{intentos} fallido. Error: {e}")
            if i < intentos - 1:
                print("Esperando 10 segundos para reintentar...")
                time.sleep(10)
            else:
                print("Todos los intentos han fallado.")
                return None

def leer_archivo(ruta):
    """Lee el contenido de un archivo."""
    try:
        with open(ruta, 'r', encoding='utf-8') as f:
            return f.read()
    except FileNotFoundError:
        return ""

def escribir_archivo(ruta, contenido):
    """Escribe contenido en un archivo."""
    with open(ruta, 'w', encoding='utf-8') as f:
        f.write(contenido)
    print(f"Archivo guardado: {ruta}")

# --- FUNCIÓN MODIFICADA Y MÁS EFICIENTE ---
def sincronizar_resumenes(dir_capitulos, ruta_resumen):
    """
    Sincroniza el archivo de resúmenes con los capítulos existentes de forma eficiente.
    Solo genera resúmenes para capítulos que no lo tengan.
    """
    print("\n--- Sincronizando resúmenes con capítulos existentes ---")
    
    # 1. Leer los resúmenes que ya existen
    resumenes_actuales = {}
    if os.path.exists(ruta_resumen):
        with open(ruta_resumen, 'r', encoding='utf-8') as f:
            for linea in f:
                match = re.match(r"Resumen del Capítulo (\d+): (.*)", linea)
                if match:
                    num_cap = int(match.group(1))
                    resumen = match.group(2).strip()
                    resumenes_actuales[num_cap] = resumen

    # 2. Obtener los capítulos que realmente existen en disco
    capitulos_existentes = set()
    for filename in os.listdir(dir_capitulos):
        match = re.match(r"Capitulo_(\d+)\.md", filename)
        if match:
            capitulos_existentes.add(int(match.group(1)))

    # 3. Sincronizar:
    resumenes_sincronizados = {}
    resumenes_generados = 0
    
    # Itera hasta el capítulo máximo que exista para asegurar que no haya huecos
    max_capitulo = max(capitulos_existentes) if capitulos_existentes else 0
    
    for i in range(1, max_capitulo + 1):
        if i not in capitulos_existentes:
            continue # Si el capítulo fue borrado, simplemente lo ignoramos

        if i in resumenes_actuales:
            # El resumen ya existe y el capítulo también, lo mantenemos
            resumenes_sincronizados[i] = resumenes_actuales[i]
        else:
            # El capítulo existe pero no tiene resumen, hay que generarlo
            print(f"Falta resumen para el Capítulo {i}. Generando...")
            ruta_capitulo = os.path.join(dir_capitulos, f"Capitulo_{i}.md")
            contenido_capitulo = leer_archivo(ruta_capitulo)
            if contenido_capitulo:
                prompt_resumen = textwrap.dedent(f"""
                    Resume el siguiente texto en 3-4 frases clave, capturando los eventos y desarrollos de personajes más importantes. Este es el texto:
                    {contenido_capitulo}
                """)
                nuevo_resumen = llamar_a_openai(prompt_resumen, MODELO_ARQUITECTO)
                if nuevo_resumen:
                    resumenes_sincronizados[i] = nuevo_resumen
                    resumenes_generados += 1
    
    # 4. Reescribir el archivo de resúmenes de forma ordenada
    with open(ruta_resumen, 'w', encoding='utf-8') as f:
        for i in sorted(resumenes_sincronizados.keys()):
            f.write(f"Resumen del Capítulo {i}: {resumenes_sincronizados[i]}\n")

    print(f"Sincronización finalizada. Se generaron {resumenes_generados} nuevos resúmenes.")
    
def paso_1_generar_sinopsis(ruta_sinopsis):
    print("\n--- PASO 1: Generando Sinopsis ---")
    prompt = f"Eres un escritor experto. A partir de la siguiente idea, genera una sinopsis detallada de unas 1000 palabras que cubra toda la historia, de principio a fin, incluyendo los giros argumentales principales y el desenlace. La idea es: '{IDEA_ORIGINAL}'. Escríbela en {IDIOMA}."
    
    sinopsis = llamar_a_openai(prompt, MODELO_ARQUITECTO)
    if sinopsis:
        escribir_archivo(ruta_sinopsis, sinopsis)
    return sinopsis

def paso_2_generar_biblia(sinopsis, ruta_biblia):
    print("\n--- PASO 2: Generando Biblia de Personajes y Tono ---")
    prompt = f"Eres un novelista y world-builder. Basándote en la siguiente sinopsis, crea una 'biblia' para la novela. Debe incluir:\n1. Descripción detallada (física, psicológica, motivaciones, arco narrativo) de los 3-4 personajes principales.\n2. Descripción de 2-3 personajes secundarios importantes.\n3. Descripción de las localizaciones clave.\n4. Definición del tono general de la novela (ej: oscuro, cínico, esperanzador, etc.).\n\nSINOPSIS:\n{sinopsis}"
    
    biblia = llamar_a_openai(prompt, MODELO_ARQUITECTO)
    if biblia:
        escribir_archivo(ruta_biblia, biblia)
    return biblia

def paso_3_generar_esquema(sinopsis, biblia, ruta_esquema):
    print("\n--- PASO 3: Generando Esquema de Capítulos ---")
    prompt = f"Eres un planificador de novelas. Teniendo en cuenta la sinopsis y la biblia de personajes, crea un esquema para una novela de {NUM_CAPITULOS} capítulos. Para cada capítulo, escribe una sola línea que resuma el evento o desarrollo principal que debe ocurrir. El formato debe ser 'CAPÍTULO X: [resumen del capítulo]'.\n\nSINOPSIS:\n{sinopsis}\n\nBIBLIA:\n{biblia}"

    esquema = llamar_a_openai(prompt, MODELO_ARQUITECTO)
    if esquema:
        escribir_archivo(ruta_esquema, esquema)
    return esquema
    
def leer_estado_personaje(ruta_estado):
    """Lee el estado emocional del protagonista hasta el último capítulo escrito."""
    if os.path.exists(ruta_estado):
        with open(ruta_estado, 'r', encoding='utf-8') as f:
            return f.read()
    return "(Aún no se ha definido un estado emocional para el personaje.)"
    
def leer_ultimos_estados(ruta_estado, n=3):
    """Devuelve las últimas n entradas de estado emocional (Capítulo X: ...) del archivo."""
    if not os.path.exists(ruta_estado):
        return "(No hay estado emocional previo definido.)"
    with open(ruta_estado, 'r', encoding='utf-8') as f:
        lineas = [l.rstrip('\n') for l in f.readlines()]

    # Particiona por bloques que empiezan con 'Capítulo'
    bloques = []
    bloque_actual = []
    for linea in lineas:
        if linea.strip().lower().startswith("capítulo"):
            if bloque_actual:
                bloques.append("\n".join(bloque_actual).strip())
            bloque_actual = [linea]
        else:
            if bloque_actual or linea.strip():
                bloque_actual.append(linea)
    if bloque_actual:
        bloques.append("\n".join(bloque_actual).strip())

    if not bloques:
        return "(No hay estado emocional previo definido.)"

    # Toma las últimas n entradas
    seleccion = bloques[-n:]
    return "\n\n".join(seleccion)    
    
def actualizar_estado_personaje(ruta_estado, cap_num, nuevo_estado):
    """
    Inserta o reemplaza el bloque 'Capítulo X:' en estado_personaje.txt
    y reescribe el archivo ORDENADO por número de capítulo.
    """
    bloques = {}  # {int: str}

    # Carga existente (si hay)
    if os.path.exists(ruta_estado):
        with open(ruta_estado, 'r', encoding='utf-8') as f:
            lineas = [l.rstrip('\n') for l in f.readlines()]

        cap_actual = None
        acumulado = []
        for linea in lineas:
            if linea.strip().lower().startswith("capítulo"):
                # guarda el bloque anterior
                if cap_actual is not None:
                    bloques[cap_actual] = "\n".join(acumulado).strip()
                    acumulado = []
                # extrae número
                try:
                    num = int("".join(c for c in linea if c.isdigit()))
                except ValueError:
                    num = None
                cap_actual = num
                acumulado.append(linea)
            else:
                if cap_actual is not None or linea.strip():
                    acumulado.append(linea)
        if cap_actual is not None:
            bloques[cap_actual] = "\n".join(acumulado).strip()

    # Reemplaza/inserta el capítulo actualizado
    bloques[cap_num] = f"Capítulo {cap_num}:\n{nuevo_estado}".strip()

    # Reescribe ordenado por número
    with open(ruta_estado, 'w', encoding='utf-8') as f:
        first = True
        for num in sorted(k for k in bloques.keys() if isinstance(k, int)):
            if not first:
                f.write("\n\n")
            f.write(bloques[num])
            first = False

def leer_ultimos_resumenes(ruta_resumen, n=5):
    if not os.path.exists(ruta_resumen):
        return ""
    with open(ruta_resumen, 'r', encoding='utf-8') as f:
        lineas = [l.rstrip('\n') for l in f.readlines() if l.strip()]
    # Cada resumen es 1 línea tipo "Resumen del Capítulo X: ..."
    return "\n".join(lineas[-n:])


def paso_4_escribir_capitulos(sinopsis, biblia, esquema, dir_capitulos, ruta_resumen):
    print("\n--- PASO 4: Escribiendo los Capítulos (comprobando existentes) ---")
    
    lineas_capitulos = [linea for linea in esquema.split('\n') if linea.strip().upper().startswith('CAPÍTULO')]
    capitulos_escritos_en_sesion = 0

    for i in range(1, NUM_CAPITULOS + 1):
        
        ruta_capitulo = os.path.join(dir_capitulos, f"Capitulo_{i}.md")
        
        if os.path.exists(ruta_capitulo):
            print(f"Capítulo {i} ya existe. Saltando.")
            continue

        if CAPITULOS_A_ESCRIBIR > 0 and capitulos_escritos_en_sesion >= CAPITULOS_A_ESCRIBIR:
            print(f"\nLímite de {CAPITULOS_A_ESCRIBIR} capítulos para esta sesión alcanzado. Deteniendo.")
            break

        print(f"\n--- Procesando Capítulo {i}/{NUM_CAPITULOS} ---")
        
        resumen_progresivo = leer_ultimos_resumenes(ruta_resumen, n=5)
        
        try:
            objetivo_capitulo = lineas_capitulos[i-1]
        except IndexError:
            print(f"Aviso: No se encontró una línea para el capítulo {i} en el esquema. Se improvisará.")
            objetivo_capitulo = f"CAPÍTULO {i}: Continuar la historia de forma lógica después del capítulo {i-1}, manteniendo el arco emocional y la tensión."

        contenido_capitulo_anterior = ""
        if i > 1:
            ruta_capitulo_anterior = os.path.join(dir_capitulos, f"Capitulo_{i-1}.md")
            contenido_capitulo_anterior = leer_archivo(ruta_capitulo_anterior)
            if not contenido_capitulo_anterior:
                 contenido_capitulo_anterior = "(El capítulo anterior estaba vacío o no se pudo leer)."
        else:
            contenido_capitulo_anterior = "Este es el primer capítulo, no hay capítulo anterior."
        
        ruta_estado = os.path.join(DIRECTORIO_NOVELA, "estado_personaje.txt")
        estado_personaje = leer_ultimos_estados(ruta_estado, n=3)

        prompt_escritura = textwrap.dedent(f"""
            Eres un novelista profesional en español. Tu escritura es clara, fluida y emocionalmente coherente. 
            Adapta el tono y el registro al género y atmósfera de la historia (romántico, histórico, 
            policíaco, fantástico, costumbrista, etc.), pero mantén siempre un lenguaje natural y cercano. 

            ⚠️ Importante: escribe con estilo **contenido y realista**. 
            Evita anglicismos, tecnicismos, metáforas forzadas o frases que suenen traducidas. 
            No inventes giros poéticos innecesarios ni busques impresionar: prioriza la naturalidad, 
            la precisión y la conexión emocional del lector con los personajes. 
            Si algo puede decirse en español sencillo, elige siempre la palabra más común. 

            Escribe el **Capítulo {i}** de la novela. Usa **tercera persona limitada**, centrada en el personaje principal del capítulo, 
            de modo que el lector perciba el mundo a través de sus sentidos, pensamientos y emociones. 
            Muestra más de lo que explicas: deja que las acciones, los gestos y los silencios transmitan el estado interior.

            **Diálogos:** utiliza guiones largos (—) al estilo español. Cada intervención empieza en una nueva línea. 
            Las acotaciones del narrador van entre guiones. Evita signos redundantes o fórmulas teatrales.

            **Ritmo narrativo:**
            - Empieza con una acción, sensación o pensamiento que sitúe al lector en la escena sin rodeos.
            - Alterna párrafos breves y otros más pausados, buscando una lectura viva pero equilibrada.
            - Cierra con una imagen, idea o emoción que deje una sensación de continuidad o cambio.

            **Tono general:**
            Español contemporáneo, humano, sin pretensiones. 
            Evita frases hechas, comparaciones rebuscadas o repeticiones de estructura. 
            Mantén la voz narrativa limpia y coherente de principio a fin.

            **Contexto de referencia (no lo repitas literalmente):**
            - SINOPSIS GENERAL: {sinopsis}
            - BIBLIA DE PERSONAJES Y TONO: {biblia}
            - RESUMEN DE CAPÍTULOS ANTERIORES: {resumen_progresivo}
            - CAPÍTULO ANTERIOR ({i-1}) para continuidad:
              ```
              {contenido_capitulo_anterior}
              ```

            **Objetivo narrativo de este capítulo ({i}):**
            {objetivo_capitulo}

            Indicaciones finales:
            - Mantén coherencia emocional con lo vivido en capítulos previos.
            - Ajusta el nivel de lenguaje al público general.
            - Evita improvisaciones o adornos innecesarios.
            - No incluyas títulos ni explicaciones fuera de la narración.
            - Escribe el texto en {IDIOMA}, con una extensión aproximada de {PALABRAS_POR_CAPITULO_APROX} palabras.
        """)

        
        texto_capitulo = llamar_a_openai(prompt_escritura, MODELO_ESCRITOR, temperatura=1)
        
        if texto_capitulo:
            escribir_archivo(ruta_capitulo, texto_capitulo)

            prompt_resumen = textwrap.dedent(f"""
                Resume el siguiente capítulo en 5-7 frases claras, incluyendo:
                - Qué personajes intervinieron.
                - Qué decisiones importantes tomaron.
                - Cómo terminó emocional o físicamente la escena final. 
                Este es el texto:
                {texto_capitulo}
            """)
            resumen_nuevo = llamar_a_openai(prompt_resumen, MODELO_ARQUITECTO, temperatura=1)
            
            if resumen_nuevo:
                with open(ruta_resumen, 'a', encoding='utf-8') as f:
                    f.write(f"Resumen del Capítulo {i}: {resumen_nuevo}\n")
                print(f"Resumen del capítulo {i} añadido al registro.")
                
            # --- NUEVA SECCIÓN: actualización automática del estado emocional ---
            prompt_estado = textwrap.dedent(f"""
                Resume en 3-4 frases cómo evoluciona el estado emocional del protagonista en este capítulo.
                Explica cómo se siente al inicio y cómo cambia al final.
                Texto:
                {texto_capitulo}
            """)
            nuevo_estado = llamar_a_openai(prompt_estado, MODELO_ARQUITECTO, temperatura=1)
            if nuevo_estado:
                ruta_estado = os.path.join(DIRECTORIO_NOVELA, "estado_personaje.txt")
                actualizar_estado_personaje(ruta_estado, i, nuevo_estado)
                print(f"Estado emocional del capítulo {i} actualizado/ordenado en el registro.")               
            
            capitulos_escritos_en_sesion += 1

def paso_5_unificar_novela(dir_capitulos, ruta_final):
    print("\n--- PASO 5: Unificando todos los capítulos en un solo documento ---")
    with open(ruta_final, 'w', encoding='utf-8') as f_final:
        for i in range(1, NUM_CAPITULOS + 1):
            ruta_capitulo = os.path.join(dir_capitulos, f"Capitulo_{i}.md")
            contenido_capitulo = leer_archivo(ruta_capitulo)
            
            if contenido_capitulo:
                f_final.write(f"# Capítulo {i}\n\n")
                f_final.write(contenido_capitulo)
                f_final.write("\n\n")
    print(f"¡Novela completa guardada en {ruta_final}!")


def main():
    if not os.path.exists(DIRECTORIO_NOVELA):
        os.makedirs(DIRECTORIO_NOVELA)
        print(f"Directorio creado: {DIRECTORIO_NOVELA}")
    
    dir_capitulos = os.path.join(DIRECTORIO_NOVELA, "capitulos")
    if not os.path.exists(dir_capitulos):
        os.makedirs(dir_capitulos)

    ruta_sinopsis = os.path.join(DIRECTORIO_NOVELA, "sinopsis.txt")
    ruta_biblia = os.path.join(DIRECTORIO_NOVELA, "biblia.txt")
    ruta_esquema = os.path.join(DIRECTORIO_NOVELA, "capitulos.txt")
    ruta_resumen = os.path.join(DIRECTORIO_NOVELA, "resumen_progresivo.txt")
    ruta_final = os.path.join(DIRECTORIO_NOVELA, "Novela_Completa.md")

    # --- FASE DE PLANIFICACIÓN ---
    if not os.path.exists(ruta_sinopsis):
        sinopsis = paso_1_generar_sinopsis(ruta_sinopsis)
        if not sinopsis: return
    else:
        print("\n--- PASO 1: Sinopsis ya existe. Saltando. ---")
        sinopsis = leer_archivo(ruta_sinopsis)

    if not os.path.exists(ruta_biblia):
        biblia = paso_2_generar_biblia(sinopsis, ruta_biblia)
        if not biblia: return
    else:
        print("\n--- PASO 2: Biblia ya existe. Saltando. ---")
        biblia = leer_archivo(ruta_biblia)

    if not os.path.exists(ruta_esquema):
        esquema = paso_3_generar_esquema(sinopsis, biblia, ruta_esquema)
        if not esquema: return
    else:
        print("\n--- PASO 3: Esquema ya existe. Saltando. ---")
        esquema = leer_archivo(ruta_esquema)
    
    # --- SINCRONIZACIÓN DE RESÚMENES ---
    # Llama a la nueva función eficiente en lugar de la antigua
    sincronizar_resumenes(dir_capitulos, ruta_resumen)

    print("\n" + "="*50)
    print("FASE DE PLANIFICACIÓN Y SINCRONIZACIÓN DE RESÚMENES COMPLETADA.")
    print(f"Por favor, revisa los archivos en la carpeta '{DIRECTORIO_NOVELA}'.")
    print("El archivo 'resumen_progresivo.txt' está ahora actualizado.")
    print("\nSi estás conforme, pulsa 'Enter' para comenzar a escribir los capítulos que falten.")
    print("="*50)
    try:
        input()
    except EOFError:
        print("(Sin entrada interactiva; continuando automáticamente.)")

    # --- FASE DE ESCRITURA ---
    paso_4_escribir_capitulos(sinopsis, biblia, esquema, dir_capitulos, ruta_resumen)
    paso_5_unificar_novela(dir_capitulos, ruta_final)
    
    print("\n🎉 ¡PROCESO DE ESCRITURA DE LA NOVELA FINALIZADO! 🎉")


if __name__ == "__main__":
    main()