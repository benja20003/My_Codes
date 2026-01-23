#include "TCanvas.h"
#include "TH3F.h"
#include "TPolyLine3D.h"
#include "TPolyMarker3D.h"
#include "TRandom3.h"
#include "TLeaf.h"
#include "TMath.h"
#include "TStyle.h"
#include "TView.h"
#include "TROOT.h"
#include "TLegend.h"

// =======================================================
// Detector de referencia (cilindro)
// =======================================================
void DibujarCilindroReferencia(double largo, double radio, int color) {

    // tapas del cilindro
    for (int t = -1; t <= 1; t += 2) {
        TPolyLine3D *c = new TPolyLine3D(37);
        for (int i = 0; i <= 36; ++i) {
            double ang = i * 10 * TMath::DegToRad();
            c->SetPoint(i,
                        t * largo,
                        radio * TMath::Sin(ang),
                        radio * TMath::Cos(ang));
        }
        c->SetLineColor(color);
        c->SetLineStyle(2);
        c->SetLineWidth(1);
        c->Draw("same");
    }

    // costillas
    for (int i = 0; i < 8; ++i) {
        double ang = i * 45 * TMath::DegToRad();
        TPolyLine3D *l = new TPolyLine3D(2);
        l->SetPoint(0, -largo,
                    radio * TMath::Sin(ang),
                    radio * TMath::Cos(ang));
        l->SetPoint(1, largo,
                    radio * TMath::Sin(ang),
                    radio * TMath::Cos(ang));
        l->SetLineColor(color);
        l->SetLineStyle(3);
        l->Draw("same");
    }
}

// =======================================================
// Visualización principal
// =======================================================
void visualizar_scattering_muon_muon() {

    TTree *tree = (TTree*)gDirectory->Get("Delphes");
    if (!tree) {
        printf("ERROR: carga primero el archivo Delphes.root\n");
        return;
    }

    // estilo general
    gStyle->SetOptStat(0);
    gStyle->SetCanvasPreferGL(kTRUE);

    // eliminar canvas previo
    if (auto old = (TCanvas*)gROOT->GetListOfCanvases()->FindObject("c1"))
        delete old;

    // canvas grande y rectangular (ideal para navegador)
    TCanvas *c1 = new TCanvas(
        "c1",
        "Visualizacion Final UNAB",
        10, 10, 1800, 1000
    );
    c1->SetFillColor(kWhite);

    // usar TODO el pad disponible
    c1->cd();
    gPad->SetPad(0.0, 0.0, 1.0, 1.0);

    // márgenes mínimos (clave en JSROOT)
    gPad->SetLeftMargin(0.04);
    gPad->SetRightMargin(0.02);
    gPad->SetTopMargin(0.04);
    gPad->SetBottomMargin(0.04);

    // ---------------------------------------------------
    // Marco 3D invisible
    // ---------------------------------------------------
    double r = 2000.0;
    TH3F *frame = new TH3F("frame", "",
                           1, -r, r,
                           1, -r, r,
                           1, -r, r);
    frame->SetStats(0);
    frame->GetXaxis()->SetTitle("Pz [GeV]");
    frame->GetYaxis()->SetTitle("Py [GeV]");
    frame->GetZaxis()->SetTitle("Px [GeV]");

    frame->GetXaxis()->SetTitleSize(0.045);
    frame->GetYaxis()->SetTitleSize(0.045);
    frame->GetZaxis()->SetTitleSize(0.045);

    frame->GetXaxis()->SetLabelSize(0.04);
    frame->GetYaxis()->SetLabelSize(0.04);
    frame->GetZaxis()->SetLabelSize(0.04);

    frame->GetXaxis()->SetTitleFont(42);
    frame->GetYaxis()->SetTitleFont(42);
    frame->GetZaxis()->SetTitleFont(42);

    frame->GetXaxis()->SetLabelFont(42);
    frame->GetYaxis()->SetLabelFont(42);
    frame->GetZaxis()->SetLabelFont(42);

    frame->GetXaxis()->SetTitleOffset(2.0);
    frame->GetYaxis()->SetTitleOffset(2.1);
    frame->GetZaxis()->SetTitleOffset(1.8);

    frame->GetXaxis()->SetTickLength(0.02);
    frame->GetYaxis()->SetTickLength(0.02);
    frame->GetZaxis()->SetTickLength(0.02);

    frame->Draw("box");

    // ---------------------------------------------------
    // Vista 3D (aquí se controla la geometría)
    // ---------------------------------------------------
    TView *view = TView::CreateView(1);
    view->SetRange(-r, -r, -r, r, r, r);
    Int_t irep = 0;
    view->SetView(35, 25, 0, irep); // ángulo inicial cómodo

    // detector
    DibujarCilindroReferencia(1500, 1000, kGray+2);

    // ---------------------------------------------------
    // Lectura del árbol
    // ---------------------------------------------------
    TLeaf *lp = tree->GetLeaf("Muon.PT");
    TLeaf *le = tree->GetLeaf("Muon.Eta");
    TLeaf *lf = tree->GetLeaf("Muon.Phi");
    TLeaf *lc = tree->GetLeaf("Muon.Charge");
    TLeaf *ls = tree->GetLeaf("Muon_size");

    TRandom3 rand(0);
    int graficados = 0;
    int nEntries = tree->GetEntries();

    for (int i = 0; i < nEntries && graficados < 100; ++i) {

        if (rand.Rndm() > 0.5) continue;
        tree->GetEntry(i);

        int n = (int)ls->GetValue();
        bool evento_dibujado = false;

        for (int j = 0; j < n; ++j) {

            double pt = lp->GetValue(j);
            if (pt < 120) continue;

            // momentos
            double pz = pt * TMath::SinH(le->GetValue(j));
            double py = pt * TMath::Sin(lf->GetValue(j));
            double px = pt * TMath::Cos(lf->GetValue(j));

            // traza
            TPolyLine3D *l = new TPolyLine3D(2);
            l->SetPoint(0, 0, 0, 0);
            l->SetPoint(1, pz, py, px);
            l->SetLineColor(kOrange+7);
            l->SetLineWidth(3);
            l->Draw("same");

            // hit final
            TPolyMarker3D *h = new TPolyMarker3D(1);
            h->SetPoint(0, pz, py, px);
            h->SetMarkerStyle(21);
            h->SetMarkerSize(1.8);
            h->SetMarkerColor(
                (lc->GetValue(j) > 0) ? kRed : kBlue
            );
            h->Draw("same");

            evento_dibujado = true;
        }

        if (evento_dibujado) graficados++;
    }

    // ---------------------------------------------------
    // Leyenda
    // ---------------------------------------------------
    TPolyLine3D *lref = new TPolyLine3D(2);
    lref->SetLineColor(kOrange+7);
    lref->SetLineWidth(3);

    TPolyMarker3D *pref = new TPolyMarker3D(1);
    pref->SetMarkerStyle(21);
    pref->SetMarkerColor(kRed);

    TPolyMarker3D *nref = new TPolyMarker3D(1);
    nref->SetMarkerStyle(21);
    nref->SetMarkerColor(kBlue);

    TLegend *leg = new TLegend(0.62, 0.78, 0.95, 0.95);
    leg->SetHeader("Scattering Muon-Muon (3 TeV)");
    leg->AddEntry(lref, "Trazas", "l");
    leg->AddEntry(pref, "Mu+", "p");
    leg->AddEntry(nref, "Mu-", "p");
    leg->SetTextSize(0.03);
    leg->SetFillStyle(0);
    leg->Draw();

    c1->Modified();
    c1->Update();

    printf("Visualizacion 3D optimizada para navegador generada.\n");
}
