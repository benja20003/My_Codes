import ROOT   # Importamos PyROOT (la conexión entre Python y las herramientas del CERN)
import os     # Librería 'Operating System' para navegar por carpetas y archivos
import array  # Necesario para convertir listas de Python a 'buffers' de memoria de C++

# =============================================================================
#  PARÁMETROS DE USUARIO (EDITAR AQUÍ)
#  Aquí controlas toda la física y la configuración del script.
# =============================================================================

# Ruta principal donde están tus carpetas con los .txt
CARPETA_RAIZ = "/home/cactus-unab/Desktop/Benjamin Bustos/Caracterizacion_centellador_nuevo2"

# Definición de la VENTANA DE BASELINE (Ruido de fondo)
# Tiempo inicial y final (en microsegundos) donde la señal debería ser plana.
T_BASE_INICIO = -0.20 
T_BASE_FIN    = -0.05 

# Definición del CORTE DE INTEGRACIÓN
# Tiempo máximo (us) hasta donde sumaremos carga. Lo que pase después se ignora.
T_CORTE_INTEGRACION = 0.3974 

# Parámetros Físicos del Instrumento
RESISTENCIA_OHM = 50.0   # Impedancia de entrada del osciloscopio (50 Ohm es estándar)
UNIDAD_CARGA    = "pC"   # Opciones: "pC" (picoCoulombs), "C" (Coulombs), "raw" (mV*us)


# Visualizacion
MODO_INTERACTIVO =True

# =============================================================================
# 1. CONFIGURACIÓN DE ESTILO (Calidad Científica)
# =============================================================================
def configurar_estilo():
    """
    Ajusta el estilo visual de ROOT para que los gráficos se vean limpios,
    profesionales y listos para un paper o tesis (Fondo blanco, letra legible).
    """
    ROOT.gROOT.SetBatch(not MODO_INTERACTIVO)        # [IMPORTANTE] Ejecuta en modo "batch": no abre ventanas emergentes.
                                     # Esto hace que el código sea mucho más rápido y no bloquee tu PC.
    
    ROOT.gStyle.SetOptStat(1111)     # Muestra cuadro de estadísticas (Entradas, Media, RMS, Integral)
    ROOT.gStyle.SetCanvasColor(0)    # Pone el fondo del lienzo (Canvas) en blanco (0)
    ROOT.gStyle.SetPadColor(0)       # Pone el fondo de los paneles (Pads) en blanco
    ROOT.gStyle.SetPadTickX(1)       # Dibuja las marcas (ticks) del eje X también arriba (estilo espejo)
    ROOT.gStyle.SetPadTickY(1)       # Dibuja las marcas del eje Y también a la derecha
    ROOT.gStyle.SetTitleSize(0.045, "XY") # Aumenta el tamaño de los títulos de los ejes X e Y
    ROOT.gStyle.SetLabelSize(0.04, "XY")  # Aumenta el tamaño de los números en los ejes
    ROOT.gStyle.SetLineWidth(2)      # Grosor por defecto de las líneas

# =============================================================================
# 2. FUNCIÓN DE LECTURA DE DATOS
# =============================================================================
def leer_archivo_txt(ruta_txt):
    """
    Lee el archivo .txt crudo y lo convierte en estructuras de datos útiles.
    Retorna:
        - arr_tiempos: Un array de C++ con los tiempos (Eje X)
        - matriz_eventos: Una lista de arrays de C++, donde cada uno es un pulso (Eje Y)
    """
    tiempos = []        # Lista temporal para guardar la columna de tiempo
    matriz_raw = []     # Lista temporal para guardar las columnas de voltajes (listas de listas)
    
    # Verificación de seguridad: si el archivo no existe, avisamos y salimos.
    if not os.path.exists(ruta_txt):
        print(f"[ERROR] No se encontró el archivo: {ruta_txt}")
        return None, None

    # Abrimos el archivo en modo lectura ('r')
    with open(ruta_txt, 'r') as f:
        primera_linea = True # Bandera para saber si estamos leyendo la primera fila
        
        for linea in f:
            linea = linea.strip()   # Eliminamos espacios en blanco al inicio/final y saltos de línea (\n)
            if not linea: continue  # Si la línea quedó vacía, la saltamos (continue)
            
            partes = linea.split()  # Dividimos la línea por espacios o tabulaciones
            
            # Convertimos cada pedazo de texto a número flotante (decimal)
            try:
                valores = [float(x) for x in partes]
            except ValueError:
                continue # Si hay texto que no es número, saltamos la línea
            
            # La primera columna (índice 0) siempre es el TIEMPO
            tiempos.append(valores[0])
            
            # El resto de columnas (1 en adelante) son los EVENTOS (pulsos)
            # Si es la primera línea, necesitamos crear las "cajas" (listas) para cada evento
            if primera_linea:
                num_eventos = len(valores) - 1 # Restamos 1 porque la primera es tiempo
                for _ in range(num_eventos):
                    matriz_raw.append([]) # Agregamos una lista vacía por cada evento detectado
                primera_linea = False     # Ya no es la primera línea, bajamos la bandera
            
            # Guardamos el voltaje en la lista correspondiente a su evento
            for i in range(num_eventos):
                # matriz_raw[0] es el evento 1, matriz_raw[1] es el evento 2, etc.
                # valores[i+1] es el voltaje correspondiente (desplazado 1 por el tiempo)
                matriz_raw[i].append(valores[i+1])
                
    # --- CONVERSIÓN CRÍTICA PARA ROOT ---
    # ROOT está hecho en C++, así que no entiende las listas de Python directamente.
    # Usamos 'array.array' con código de tipo 'd' (double precision float) para traducirlo.
    
    arr_tiempos = array.array('d', tiempos) # Convertimos tiempos
    
    # Convertimos cada lista de voltajes en un array de C++
    matriz_eventos = [array.array('d', evento) for evento in matriz_raw]
    
    return arr_tiempos, matriz_eventos

# =============================================================================
# 3. FUNCIÓN DE ANÁLISIS (El Motor Físico)
# =============================================================================
def analizar_muestra(ruta_txt, nombre_muestra):
    """
    Función principal que procesa una sola muestra (archivo .txt).
    Realiza: Baseline, Integración, Gráfico de Nube e Histograma.
    """
    
    print(f"   -> Analizando muestra: {nombre_muestra}")
    
    # 1. Obtenemos los datos limpios
    tiempos, eventos = leer_archivo_txt(ruta_txt)
    
    # Si algo falló en la lectura, abortamos esta muestra
    if tiempos is None or len(eventos) == 0:
        return

    n_puntos = len(tiempos)      # Cantidad de puntos por pulso
    n_eventos = len(eventos)     # Cantidad total de pulsos (eventos)
    dt = tiempos[1] - tiempos[0] # Paso de tiempo (delta t) para la integral
    
    # --- CÁLCULO DE FACTORES DE CONVERSIÓN ---
    # Convertimos de [mV * us] a la unidad deseada.
    # Base: 1 mV = 1e-3 V, 1 us = 1e-6 s. -> 1e-9 V*s
    factor = 1e-9 / RESISTENCIA_OHM # Esto nos da Coulombs (C)
    
    label_y_hist = "Carga [C]" # Etiqueta por defecto
    
    if UNIDAD_CARGA == "pC":
        factor *= 1e12 # Multiplicamos por 10^12 para pasar de C a pC
        label_y_hist = "Carga [pC]"
    elif UNIDAD_CARGA == "raw":
        factor = 1.0
        label_y_hist = "Area [mV * #mus]"

    # Listas para almacenar los resultados calculados
    lista_cargas = []
    carga_min, carga_max = 1e9, -1e9 # Valores iniciales extremos para buscar min/max real

    # --- PREPARACIÓN DE GRÁFICOS ROOT ---
    # TMultiGraph permite superponer muchas líneas (grafico de nube)
    mg = ROOT.TMultiGraph()
    mg.SetTitle(f"Pulsos: {nombre_muestra};Tiempo [#mus];Amplitud [mV]")

    # --- BUCLE PRINCIPAL: PROCESAR CADA PULSO ---
    for i in range(n_eventos):
        voltajes = eventos[i] # Array con los voltajes de este evento específico
        
        # --- PASO A: CÁLCULO DE BASELINE (Línea Base) ---
        # Filtramos los voltajes que caen dentro de la ventana de tiempo definida por el usuario
        # zip(tiempos, voltajes) crea pares (t, v) para poder verificar la condición de tiempo
        vals_base = [v for t, v in zip(tiempos, voltajes) if T_BASE_INICIO <= t <= T_BASE_FIN]
        
        # Calculamos el promedio. Si la lista está vacía (error de rango), la baseline es 0.
        baseline = sum(vals_base) / len(vals_base) if len(vals_base) > 0 else 0.0

        # --- PASO B: INTEGRACIÓN (Cálculo de Carga) ---
        integral = 0.0
        for k in range(n_puntos):
            t = tiempos[k]
            v = voltajes[k]
            
            # Si pasamos el tiempo de corte, detenemos la integración (cortamos la cola)
            if t > T_CORTE_INTEGRACION: 
                break
            
            # Fórmula Física: V_corregido = (Baseline - Señal)
            # Como los pulsos son negativos, (Base - Señal) da un valor positivo.
            v_corregido = (baseline - v)
            
            # Suma de Riemann: Altura * Base (Voltaje * dt)
            integral += v_corregido * dt
            
        # Convertimos el área a la unidad física (pC o C)
        carga_final = integral * factor
        lista_cargas.append(carga_final)
        
        # Actualizamos los máximos y mínimos para ajustar el histograma después
        if carga_final < carga_min: carga_min = carga_final
        if carga_final > carga_max: carga_max = carga_final

        # --- PASO C: LLENADO DEL GRÁFICO VISUAL ---
        # Solo agregamos los primeros 200 eventos al gráfico para no saturar la memoria gráfica
        if i <= 200:
            # Creamos un TGraph individual para este pulso
            g = ROOT.TGraph(n_puntos, tiempos, voltajes)
            # Color azul (kBlue) con mucha transparencia (0.05) para ver la densidad de la nube
            g.SetLineColorAlpha(ROOT.kBlue, 0.05) 
            mg.Add(g) # Lo añadimos al multigraph

    # --- CREACIÓN DEL HISTOGRAMA ---
    # Calculamos un margen del 10% para que el histograma no quede apretado en los bordes
    margen = (carga_max - carga_min) * 0.1
    if margen == 0: margen = 1.0 # Seguridad por si todos los pulsos son idénticos
    
    # Definimos el histograma TH1D (1 Dimensión, Double precision)
    # Sintaxis: ("NombreInterno", "Titulo;EjeX;EjeY", n_bins, min, max)
    hCarga = ROOT.TH1D("hCarga", f"Espectro de Carga;{label_y_hist};Cuentas", 
                       100, carga_min - margen, carga_max + margen)
    
    # Llenamos el histograma con los datos calculados
    for c in lista_cargas:
        hCarga.Fill(c)


# =========================================================================
    # BLOQUE DE AJUSTE (FIT)
    # =========================================================================
    
    # 1. Encontrar dónde está el pico real del histograma
    bin_max = hCarga.GetMaximumBin()
    pico_x = hCarga.GetXaxis().GetBinCenter(bin_max)
    sigma_aprox = hCarga.GetRMS()  # Estimación del ancho
    
    # Definimos un rango visual alrededor del pico para que el ajuste no se distraiga con la cola
    rango_min_fit = pico_x - sigma_aprox
    rango_max_fit = pico_x + (sigma_aprox * 2.0) # Damos más espacio a la derecha por la cola

    print(f"      -> Ajustando en rango: [{rango_min_fit:.1f}, {rango_max_fit:.1f}] pC")

    # OPCIÓN 1: Ajuste Gaussiano (Prueba este primero, suele ser mejor para Am-241)
    #fit_func = ROOT.TF1("fit_gaus", "gaus", rango_min_fit, rango_max_fit)
    #fit_func.SetLineColor(ROOT.kGreen + 2) # Color Verde Oscuro
    #fit_func.SetLineWidth(3)

    # OPCIÓN 2: Ajuste Landau (Si prefieres Landau, descomenta esto y comenta la Opción 1)
    fit_func = ROOT.TF1("fit_landau", "landau", rango_min_fit, rango_max_fit)
    fit_func.SetLineColor(ROOT.kRed) 

    # Ejecutar el ajuste ("R" significa respetar el rango definido, "Q" quiet/silencioso)
    hCarga.Fit(fit_func, "R Q")
    
    # Obtener resultados del Fit
    mpv_fit = fit_func.GetParameter(1) # En Gauss es la Media, en Landau es el MPV
    error_fit = fit_func.GetParError(1)

    # =========================================================================

    # --- DIBUJO Y GUARDADO ---
    # Creamos un Lienzo (Canvas) de 1400x700 pixeles
    c1 = ROOT.TCanvas("c1", "Analisis PyROOT", 1400, 700)
    c1.Divide(2, 1) # Dividimos el lienzo en 2 columnas

    # -- PANEL 1: PULSOS --
    c1.cd(1) # Seleccionamos panel izquierdo
    ROOT.gPad.SetLeftMargin(0.15) # Damos margen izquierdo para que no se corte la etiqueta "Amplitud"
    mg.Draw("AL") # Dibujamos: A=Ejes, L=Líneas conectadas

    # Dibujamos una línea vertical roja para mostrar dónde cortamos la integración
    linea_corte = ROOT.TLine(T_CORTE_INTEGRACION, -250, T_CORTE_INTEGRACION, 20)
    linea_corte.SetLineColor(ROOT.kRed)
    linea_corte.SetLineStyle(2) # 2 = Línea punteada
    linea_corte.Draw()

    # -- PANEL 2: HISTOGRAMA --
    c1.cd(2) # Seleccionamos panel derecho
    ROOT.gPad.SetLeftMargin(0.15)
    hCarga.SetFillColor(ROOT.kOrange - 9) # Rellenamos con color naranja suave
    hCarga.SetLineColor(ROOT.kBlack)      # Borde negro para las barras
    
    hCarga.Draw()

    # Generamos la ruta de guardado dentro de la carpeta de la muestra
    # os.path.dirname(ruta_txt) nos da la carpeta donde estaba el archivo original
    carpeta_destino = os.path.dirname(ruta_txt)
    nombre_archivo_png = f"{nombre_muestra}_Carga_{UNIDAD_CARGA}.png"
    ruta_png = os.path.join(carpeta_destino, nombre_archivo_png)
    
    c1.SaveAs(ruta_png) # Guardamos la imagen
    
    print(f"      [OK] Media: {hCarga.GetMean():.2f} {UNIDAD_CARGA}")

    # --- BLOQUE INTERACTIVO ---
    if MODO_INTERACTIVO:
        # Actualizamos el canvas para asegurar que se dibuje todo
        c1.Update()
        
        print("\n   [INTERACTIVO] Ventana abierta.")
        print("   -> Puedes hacer Zoom, Fit o cambiar estilos ahora.")
        print("   -> Ve al menú 'View' -> 'Editor' en la ventana para editar.")
        
        # El programa se detiene aquí hasta que tú presiones Enter en la terminal
        input("   -> Presiona [ENTER] para continuar a la siguiente muestra...")
        
        print(f"      [OK] Gráfico guardado en: {ruta_png}")
    # Limpieza (Esto cerrará la ventana cuando des Enter)
    del c1


# =============================================================================
# 4. FUNCIÓN PRINCIPAL (Driver / Ejecutor)
# =============================================================================
def procesador_fisica():
    """
    Función maestra que recorre las carpetas y manda a analizar los archivos encontrados.
    """
    
    # 1. Aplicamos la configuración estética global
    configurar_estilo()

    print("--- INICIANDO ANÁLISIS DE FÍSICA (PYROOT) ---")
    print(f"Directorio Raíz: {CARPETA_RAIZ}")
    print(f"Configuración: R={RESISTENCIA_OHM} Ohm | Unidad={UNIDAD_CARGA}")
    
    # 2. Recorremos el sistema de archivos (Walk)
    # os.walk genera un árbol de carpetas. 'root' es la carpeta actual, 'files' sus archivos.
    for root, dirs, files in os.walk(CARPETA_RAIZ):
        
        # Obtenemos el nombre de la carpeta actual (ej: "sample0_vaso...")
        nombre_carpeta = os.path.basename(root)
        
        # Construimos el nombre del archivo que esperamos encontrar (ej: "sample0_vaso... .txt")
        nombre_archivo_esperado = f"{nombre_carpeta}.txt"
        
        # Verificamos si ese archivo existe en la lista de archivos encontrados
        if nombre_archivo_esperado in files:
            # Construimos la ruta completa (path) al archivo
            ruta_completa_txt = os.path.join(root, nombre_archivo_esperado)
            
            # Llamamos a la función de análisis
            analizar_muestra(ruta_completa_txt, nombre_carpeta)

    print("\n--- PROCESO FINALIZADO ---")

# =============================================================================
# BLOQUE DE EJECUCIÓN (Entry Point)
# =============================================================================
if __name__ == "__main__":
    # Esta condición asegura que el código solo corra si lo ejecutamos directamente
    procesador_fisica()