#####################################################

#               --- Librerias ---

#####################################################
import numpy as np
import pandas as pd
import os
import sys
import ROOT  # <--- Libreria ROOT del CERN
######################################################

#              --- Parametros ---

######################################################

# --- Rutas ---
carpeta_input = "/home/cactus-unab/Desktop/Benjamin Bustos/carpeta_de_prueba_multicsv/sample0_vaso_am241ZnsMN_2"   # --- Colocar direccion de carpeta con los archivos.csv ---

carpeta_output = "Caracterizacion_centellador_nuevo1"        # --- Colocarle nombre a carpeta de salida donde se guardaran los datos ---

# --- Configuracion de lectura de headers ---
filas_header_default = 25           # --- Colocar la  cantidad de filas de Header ---

# --- Configuracion de unidades ---
usar_milivolts = True            # "True" para usar Milivots(mV) ; "False" para usar Volts(V)
usar_microsegundos = True        # "True" para usar MicroSegundos(µs) ; "False" para usar segundos(s)

print(" ")
print(" --- Leyendo Datos (Modo CSV -> TXT + Plot Interactivo) ---")



######################################################

#          --- Funciones Auxiliares ---

######################################################

def detectar_si_hay_header(ruta_archivo):
    #Revisa si la primera linea es texto o datos numericos para ver si se borra o no el Header
    try:
        with open(ruta_archivo, "r") as f:    # Abre el archivo y si algo falla se cierra solo
            primera_linea = f.readline().split(",")  #Lee la primera linea del archivo csv y la separa por comas.
            float(primera_linea[0])           # Intenta convertir el primer dato en un numero decimal
            return False                      # Si lo puede convertir a decimal significa que no hay Header, y devuelve False (osea no se aplica el borrado de filas)
    except (ValueError, IndexError):          # Si no lo puede convertir en decimal significa que hay Header, y devuelve True (osea se aplica el borrado de filas) 
        return True



def crear_ruta(ruta):
    #Crea una carpeta si no existe 
    if not os.path.exists(ruta):  # Si no existe una carpeta esta funcion la crea
        os.makedirs(ruta)


######################################################

#           --- Bloque Principal ---

######################################################

# Verificacion de la carpeta de entrada "carpeta_input".

if not os.path.isdir(carpeta_input):       #Si no existe la carpeta de entrada o esta mal escrita, detiene el programa
    print(f"[ERROR] La carpeta de entrada no existe: {carpeta_input}")
    print("Por favor, verifica la ruta en la seccion de Parametros ")
    sys.exit(1)


crear_ruta(carpeta_output)   #Crea una carpeta llamada como "carpeta_output"
archivos_csv = [f for f in os.listdir(carpeta_input) if f.endswith(".csv")]  # Toma unicamente los archivos .csv que estan en la carpeta de entrada 


if not archivos_csv:
    print(f"No se encontraron archivos .csv en: {carpeta_input}")  #Nos avisa si no se encontraron archivos .csv en la carpeta de entrada
else:
    print(f"Se encontraron {len(archivos_csv)} archivos CSV para procesar.\n") #Si encuentra archivos .csv en la carpeta de entrada nos 
                                                                               #dice cuantos archivos encontro



for nombre_archivo in archivos_csv:                               # Une las rutas de la forma Carpeta + / + Archivo
    ruta_completa = os.path.join(carpeta_input, nombre_archivo)   
    nombre_base = os.path.splitext(nombre_archivo)[0]             # Separa el nombre de la extension .csv para ocupar el mismo en los .txt 


    # --- Creacion de carpeta especifica para cada .csv ---

    subcarpeta_muestra = os.path.join(carpeta_output, nombre_base)
    crear_ruta(subcarpeta_muestra)

    print(f" --- Procesando : {nombre_archivo} ---")


    try:

        # --- deteccion de Headers ---
        tiene_header = detectar_si_hay_header(ruta_completa) # Le entrega un valor True o False dependiendo si tiene Header o no
        skip = filas_header_default if tiene_header else 0   # Le entrega un valor entero dependiendo de si tiene Header(se borran las filas, sino, no se borran) 


        # --- Carga y limpieza ---
        data = pd.read_csv(ruta_completa, skiprows=skip , header=None)  # Carga el .csv y le borra las filas si tiene Header
        columnas_a_mantener = [0] + list(range(1, data.shape[1],2))     # Elimina las columnas impares sin contar la primera, para filtrar datos temporales inecesarios
        
        # Copia de seguridad
        clean_data = data.iloc[:, columnas_a_mantener].copy()           # Deja los datos de todas las filas y las columnas ya filtradas
        
        data_final = clean_data                                       # Traspone las filas y columnas de manera que cada fila sea un evento y la primera fila la escala temporal


        # --- Conversion de unidades ---
        # Definimos la unidad para ROOT usando formato LaTeX (#mu) para que se vea el simbolo griego correcto
        unit_t_root = "#mus" if usar_microsegundos else "s"
        
        fact_t , fact_v = (1e6, "µs") if usar_microsegundos else (1.0, "s")  
        fact_v_val, unidad_v = (1000.0 , "mV") if usar_milivolts else (1.0, "V") 

        data_final.iloc[:, 0] *=fact_t         # Multiplica toda la fila del tiempo
        data_final.iloc[:, 1:] *=fact_v_val     # Multiplica todas las filas de voltaje


        # --- Creacion del .txt ---
        ruta_txt = os.path.join(subcarpeta_muestra, f"{nombre_base}.txt") 
        data_final.to_csv(ruta_txt, sep =" ", index=False, header=False, float_format= "%.5e") 
        print(f" .txt guardado en su subcarpeta")

        # =============================================================================

        #                     --- SECCION GRAFICOS ROOT ---
        
        # =============================================================================
        try:
            # NO activamos Batch mode para que se abra la ventana
            ROOT.gROOT.SetBatch(False) 
            
            ruta_png_file = os.path.join(subcarpeta_muestra, f"{nombre_base}_plot.png")
            
            tiempo_array = data_final.iloc[:, 0].to_numpy(dtype=float)
            n_points = len(tiempo_array)
            
            # Usamos sintaxis LaTeX de ROOT (#mu) en el titulo del eje X para evitar bugs visuales
            titulo_grafico = f"Osciloscopio {nombre_base};Tiempo [{unit_t_root}];Voltaje [{unidad_v}]"
            
            mg = ROOT.TMultiGraph()
            mg.SetTitle(titulo_grafico)
            
            c1 = ROOT.TCanvas("c1", "Canvas Interactivo", 800, 600)
            
            graphs_memoria = [] # Para evitar que python borre los objetos

            cols_voltaje = data_final.shape[1]
            
            for i in range(1, cols_voltaje):
                if i > 100: break # Limite visual

                voltaje_array = data_final.iloc[:, i].to_numpy(dtype=float)
                
                gr = ROOT.TGraph(n_points, tiempo_array, voltaje_array)
                
                # COLOR AZUL CLARO (Cyan)
                gr.SetLineColor(ROOT.kBlue) 
                
                mg.Add(gr)
                graphs_memoria.append(gr)

            mg.Draw("AL") 
            
            # Forzamos la actualizacion del Canvas para que puedas interactuar
            c1.Modified()
            c1.Update()
            
            # Guardamos copia automatica
            c1.SaveAs(ruta_png_file)
            print(f" .png guardado. Ventana abierta para edicion.")
            
            # --- PAUSA PARA EDITAR ---
            print(">>> El grafico esta abierto. Puedes editar el Canvas ahora.")
            input(f">>> Presiona [ENTER] para cerrar este grafico y continuar con el siguiente archivo (o terminar)...")
            
            # Cerramos el canvas actual para limpiar memoria antes del siguiente
            c1.Close()

        except Exception as e_root:
            print(f"[ERROR ROOT] Fallo al graficar: {e_root}")
            
        # =============================================================================

    except Exception as e:
        print(f"[ERROR] {nombre_archivo}: {e}")    

print(f"Lote completado, Revisa la carpeta: {carpeta_output}")
