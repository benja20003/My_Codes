#include <iostream>
#include <fstream>
#include <vector>
#include <string>
#include <sstream>
#include <cmath>
#include <algorithm>
#include <TSystem.h>
#include <TSystemDirectory.h>
#include <TList.h>
#include <TString.h>
#include <TH1D.h>
#include <TMultiGraph.h>
#include <TGraph.h>
#include <TCanvas.h>
#include <TAxis.h>
#include <TPad.h>

// ==========================================================
// FUNCIÓN DE ANÁLISIS (Motor Físico)
// ==========================================================
void analizar_muestra(TString ruta_txt, TString nombre_muestra, TString carpeta_salida, 
                      double t_base_min, double t_base_max, 
                      double t_int_max, double resistencia, TString unidad) {
    
    std::ifstream archivo(ruta_txt.Data());
    if (!archivo.is_open()) return;

    std::vector<std::vector<double>> matriz_datos;
    std::string linea;
    bool primera_linea = true;

    while (std::getline(archivo, linea)) {
        if (linea.empty()) continue;
        std::stringstream ss(linea);
        double valor;
        int col_idx = 0;
        while (ss >> valor) {
            if (primera_linea) matriz_datos.push_back(std::vector<double>());
            if (col_idx < (int)matriz_datos.size()) matriz_datos[col_idx].push_back(valor);
            col_idx++;
        }
        primera_linea = false;
    }
    archivo.close();

    if (matriz_datos.empty()) return;

    int n_puntos = matriz_datos[0].size();
    int n_eventos = matriz_datos.size() - 1;
    double dt = matriz_datos[0][1] - matriz_datos[0][0]; // dt en microsegundos

    // --- FACTORES DE CONVERSIÓN DE CARGA ---
    // Entrada: mV (miliVolts) y us (microsegundos)
    // 1 mV * 1 us = 1e-3 V * 1e-6 s = 1e-9 V*s
    double factor_conversion = 1e-9 / resistencia; // Esto da Coulombs (C)
    
    TString eje_y_hist = "Carga [C]";
    
    if (unidad == "pC") {
        factor_conversion *= 1e12; // De C a pC
        eje_y_hist = "Carga [pC]";
    } else if (unidad == "raw") {
        factor_conversion = 1.0; // Se queda en mV*us
        eje_y_hist = "Area [mV * #mus]";
    }

    // --- VECTORES PARA RESULTADOS ---
    std::vector<double> cargas;
    double carga_min = 1e9, carga_max = -1e9;

    TMultiGraph *mg = new TMultiGraph();
    mg->SetTitle(TString::Format("Pulsos: %s;Tiempo [#mus];Amplitud [mV]", nombre_muestra.Data()));

    // --- PROCESAMIENTO ---
    for (int i = 1; i <= n_eventos; i++) {
        
        // 1. BASELINE (Solo en la ventana pre-definida)
        double suma_base = 0;
        int cuentas_base = 0;
        for (int k = 0; k < n_puntos; k++) {
            double t = matriz_datos[0][k];
            if (t >= t_base_min && t <= t_base_max) {
                suma_base += matriz_datos[i][k];
                cuentas_base++;
            }
        }
        double baseline = (cuentas_base > 0) ? (suma_base / cuentas_base) : 0;

        // 2. INTEGRACIÓN CON CORTE DE COLA
        double integral = 0;
        for (int k = 0; k < n_puntos; k++) {
            double t = matriz_datos[0][k];
            
            // "Borrar baseline despues del pulso": 
            // Si pasamos el tiempo limite, dejamos de sumar (asumimos señal 0)
            if (t > t_int_max) break; 

            // (Baseline - Señal) para magnitud positiva
            double volt_corregido = (baseline - matriz_datos[i][k]);
            
            // Sumamos: Voltaje * dt
            integral += volt_corregido * dt;
        }

        // Aplicamos conversión a pC o C
        double carga_final = integral * factor_conversion;

        cargas.push_back(carga_final);
        if (carga_final < carga_min) carga_min = carga_final;
        if (carga_final > carga_max) carga_max = carga_final;

        // Graficar (Solo 100 para no pesar tanto, o quita el if para todos)
        if (i <= 200) {
            TGraph *g = new TGraph(n_puntos, matriz_datos[0].data(), matriz_datos[i].data());
            g->SetLineColorAlpha(kBlue, 0.05);
            mg->Add(g);
        }
    }

    // --- HISTOGRAMA ---
    double margen = (carga_max - carga_min) * 0.1;
    if (margen == 0) margen = fabs(carga_max)*0.1;
    if (margen == 0) margen = 1.0;

    TH1D *hCarga = new TH1D("hCarga", TString::Format("Espectro de Carga;%s;Cuentas", eje_y_hist.Data()), 
                            100, carga_min - margen, carga_max + margen);

    for (double c : cargas) hCarga->Fill(c);

    // --- DIBUJO ---
    TCanvas *c1 = new TCanvas("c1", "Analisis ROOT", 1400, 700);
    c1->Divide(2, 1);

    c1->cd(1);
    gPad->SetLeftMargin(0.15);
    mg->Draw("AL");
    
    // Línea vertical visual para mostrar donde cortaste la integración
    TLine *linea_corte = new TLine(t_int_max, -250, t_int_max, 20);
    linea_corte->SetLineColor(kRed);
    linea_corte->SetLineStyle(2);
    linea_corte->Draw();

    c1->cd(2);
    gPad->SetLeftMargin(0.15);
    hCarga->SetFillColor(kOrange - 9);
    hCarga->Draw();

    TString ruta_png = TString::Format("%s/%s/%s_Carga_%s.png", carpeta_salida.Data(), nombre_muestra.Data(), nombre_muestra.Data(), unidad.Data());
    c1->SaveAs(ruta_png);

    std::cout << "      [OK] Carga Media: " << hCarga->GetMean() << " " << unidad << std::endl;
}

// ==========================================================
// PARTE PRINCIPAL (CONFIGURACIÓN DE PARÁMETROS)
// ==========================================================
void procesador_fisica() {
    
    // --- 1. RUTA DE LA CARPETA ---
    TString carpeta_raiz = "/home/cactus-unab/Desktop/Benjamin Bustos/Caracterizacion_centellador_nuevo2";

    // --- 2. CONFIGURACIÓN DE BASELINE (Donde NO hay pulso) ---
    // Mira tu grafico: ¿Entre qué tiempos la linea es plana antes del disparo?
    double t_base_inicio = -0.20; 
    double t_base_fin    = -0.05; 

    // --- 3. CONFIGURACIÓN DE INTEGRACIÓN (Borrar cola) ---
    // ¿Hasta qué tiempo quieres integrar? Todo lo que pase después se ignora.
    double t_corte_integracion = 0.3974; 

    // --- 4. CONFIGURACIÓN FÍSICA ---
    double resistencia_ohm = 50.0;  // Impedancia del osciloscopio (Normalmente 50 Ohm)
    TString unidad_carga   = "pC";  // Opciones: "pC", "C", "raw"

    // ----------------------------------------------------------

    TSystemDirectory dir_raiz(carpeta_raiz, carpeta_raiz);
    TList *subcarpetas = dir_raiz.GetListOfFiles();
    if (!subcarpetas) return;

    TSystemFile *sub_dir;
    TIter proximo_sub_dir(subcarpetas);

    std::cout << "--- INICIANDO ANALISIS ---" << std::endl;
    std::cout << "Unidad: " << unidad_carga << " | Resistencia: " << resistencia_ohm << " Ohms" << std::endl;

    while ((sub_dir = (TSystemFile*)proximo_sub_dir())) {
        TString nombre_sub = sub_dir->GetName();
        if (sub_dir->IsDirectory() && !nombre_sub.BeginsWith(".")) {
            TString ruta_txt = TString::Format("%s/%s/%s.txt", carpeta_raiz.Data(), nombre_sub.Data(), nombre_sub.Data());
            
            std::cout << "\n[MUESTRA]: " << nombre_sub << std::endl;
            analizar_muestra(ruta_txt, nombre_sub, carpeta_raiz, 
                           t_base_inicio, t_base_fin, 
                           t_corte_integracion, resistencia_ohm, unidad_carga);
        }
    }
    std::cout << "\n--- FIN ---" << std::endl;
}
