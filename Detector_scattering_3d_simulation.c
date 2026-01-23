void visualizar_scattering_3d() {
    TTree *tree = (TTree*)gDirectory->Get("Delphes");
    if (!tree) { printf("Error: Carga el archivo .root primero.\n"); return; }

    TCanvas *c1 = (TCanvas*)gROOT->GetListOfCanvases()->FindObject("c1");
    if (!c1) c1 = new TCanvas("c1", "Event Display: Scattering Muon-Muon", 1000, 700);
    c1->Clear();

    // 1. NUBE GRIS (Fondo muy sutil)
    tree->SetMarkerStyle(1); 
    tree->SetMarkerColor(kGray);
    // Dibujamos menos puntos de fondo para evitar confusión
    tree->Draw("Muon.PT*cos(Muon.Phi) : Muon.PT*sin(Muon.Phi) : Muon.PT*sinh(Muon.Eta)", "Muon_size > 0", "P", 50);

    // 2. TRAYECTORIAS Y HITS
    int eventos_dibujados = 0;
    int nEntries = tree->GetEntries();
    TRandom3 rand(0); 

    for (int i = 0; i < nEntries && eventos_dibujados < 10; ++i) {
        tree->GetEntry(i);
        TLeaf *leafSize = tree->GetLeaf("Muon_size");
        int muon_size = leafSize ? (int)leafSize->GetValue() : 0;

        if (muon_size >= 2) {
            int color = 2 + rand.Integer(7); // Color único para identificar cada colisión
            TLeaf *leafPT = tree->GetLeaf("Muon.PT");
            TLeaf *leafEta = tree->GetLeaf("Muon.Eta");
            TLeaf *leafPhi = tree->GetLeaf("Muon.Phi");

            for (int j = 0; j < muon_size; ++j) {
                double pt = leafPT->GetValue(j);
                double eta = leafEta->GetValue(j);
                double phi = leafPhi->GetValue(j);

                // Cálculo de coordenadas
                double x_val = pt * sinh(eta); 
                double y_val = pt * sin(phi);  
                double z_val = pt * cos(phi);  

                // Dibujar línea desde el centro
                TPolyLine3D *track = new TPolyLine3D(2);
                track->SetPoint(0, 0, 0, 0); 
                track->SetPoint(1, x_val, y_val, z_val);
                track->SetLineColor(color);
                track->SetLineWidth(3); // Un poco más gruesa para que resalte
                track->Draw("same");

                // Dibujar el punto de impacto exacto
                TPolyMarker3D *hit = new TPolyMarker3D(1);
                hit->SetPoint(0, x_val, y_val, z_val);
                hit->SetMarkerStyle(20); 
                hit->SetMarkerSize(1.0);
                hit->SetMarkerColor(color);
                hit->Draw("same");
            }
            eventos_dibujados++;
        }
    }
    c1->Update();
    printf("Visualización final generada. Cada color representa una colisión completa.\n");
}
