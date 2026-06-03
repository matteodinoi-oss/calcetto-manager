import flet as ft
import json
import os
import re

DATA_FILE = "torneo_data.json"

def main(page: ft.Page):
    page.title = "Calcetto Pro: Classifica & Marcatori"
    page.theme_mode = ft.ThemeMode.DARK
    page.window_width = 1100
    page.window_height = 850
    page.scroll = "adaptive"

    # --- STATO DELL'APPLICAZIONE ---
    stato = {
        "squadre": [],
        "partite": []
    }

    # --- PERSISTENZA DATI ---
    def carica_dati():
        nonlocal stato
        if os.path.exists(DATA_FILE):
            try:
                with open(DATA_FILE, "r", encoding="utf-8") as f:
                    stato = json.load(f)
            except Exception:
                pass 

    def salva_dati():
        try:
            with open(DATA_FILE, "w", encoding="utf-8") as f:
                json.dump(stato, f, indent=4, ensure_ascii=False)
        except Exception as ex:
            print(f"Errore nel salvataggio: {ex}")

    # --- ELEMENTI GRAFICI ---
    tabella_classifica = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Squadra", weight="bold")),
            ft.DataColumn(ft.Text("Punti", weight="bold")),
            ft.DataColumn(ft.Text("GF", weight="bold")),
            ft.DataColumn(ft.Text("GS", weight="bold")),
            ft.DataColumn(ft.Text("DR", weight="bold")),
        ]
    )

    tabella_marcatori = ft.DataTable(
        columns=[
            ft.DataColumn(ft.Text("Giocatore", weight="bold")),
            ft.DataColumn(ft.Text("Squadra", weight="bold")),
            ft.DataColumn(ft.Text("Gol", weight="bold")),
        ]
    )

    storico_partite = ft.Column(spacing=10)
    rose_squadre = ft.Row(wrap=True, spacing=20)

    # Input gestione
    in_sq = ft.TextField(label="Nome Nuova Squadra", width=250, hint_text="Scrivi il nome della squadra...")
    dd_sq = ft.Dropdown(label="Seleziona Squadra", width=200)
    in_gio = ft.TextField(label="Cognome/Nome Giocatore", width=180, hint_text="Es: Simone")
    in_num = ft.TextField(label="N°", width=70, keyboard_type=ft.KeyboardType.NUMBER)
    dd_ruolo = ft.Dropdown(label="Ruolo", width=150, options=[
        ft.dropdown.Option("Portiere"), ft.dropdown.Option("Difensore"),
        ft.dropdown.Option("Centrocampista"), ft.dropdown.Option("Attaccante")
    ])

    dd_casa = ft.Dropdown(label="Squadra Casa", width=200)
    dd_trasf = ft.Dropdown(label="Squadra Trasferta", width=200)
    gol_c = ft.TextField(label="Gol Casa", width=90, keyboard_type=ft.KeyboardType.NUMBER)
    gol_t = ft.TextField(label="Gol Trasferta", width=90, keyboard_type=ft.KeyboardType.NUMBER)
    in_marcatori = ft.TextField(
        label="Marcatori (Es: Simone, Pietro 2, Simone)", 
        width=500,
        hint_text="I nomi non registrati verranno inseriti automaticamente nella squadra di appartenenza!"
    )

    # Dropdown per eliminare una squadra specifica
    dd_elimina_squadra = ft.Dropdown(label="Squadra da eliminare", width=250)

    def mostra_messaggio(testo, colore="red"):
        snack = ft.SnackBar(content=ft.Text(testo), bgcolor=colore)
        page.overlay.append(snack)
        snack.open = True
        page.update()

    # --- AGGIORNAMENTO INTERFACCIA ---
    def aggiorna_tutto():
        # 1. Classifica Squadre
        stato["squadre"].sort(key=lambda s: (s["punti"], s["gol_fatti"] - s["gol_subiti"]), reverse=True)
        tabella_classifica.rows = [
            ft.DataRow(cells=[
                ft.DataCell(ft.Text(s["nome"])),
                ft.DataCell(ft.Text(str(s["punti"]), weight="bold")),
                ft.DataCell(ft.Text(str(s["gol_fatti"]))),
                ft.DataCell(ft.Text(str(s["gol_subiti"]))),
                ft.DataCell(ft.Text(str(s["gol_fatti"] - s["gol_subiti"])))
            ]) for s in stato["squadre"]
        ]

        # 2. Classifica Marcatori di tutto il torneo
        tutti_i_marcatori = []
        for s in stato["squadre"]:
            for g in s["giocatori"]:
                if g["gol"] > 0:
                    tutti_i_marcatori.append({"nome": g["nome"], "squadra": s["nome"], "gol": g["gol"]})
        
        tutti_i_marcatori.sort(key=lambda m: m["gol"], reverse=True)
        tabella_marcatori.rows = [
            ft.DataRow(cells=[
                ft.DataCell(ft.Text(m["nome"])),
                ft.DataCell(ft.Text(m["squadra"], color="amber")),
                ft.DataCell(ft.Text(str(m["gol"]), weight="bold"))
            ]) for m in tutti_i_marcatori
        ]

        # 3. Aggiorna Dropdown delle squadre
        opzioni = [ft.dropdown.Option(s["nome"]) for s in stato["squadre"]]
        dd_sq.options = dd_casa.options = dd_trasf.options = dd_elimina_squadra.options = opzioni

        # 4. Visualizzazione delle Rose delle Squadre
        rose_squadre.controls = []
        for s in stato["squadre"]:
            righe_giocatori = []
            if not s["giocatori"]:
                righe_giocatori.append(ft.Text("Nessun giocatore registrato", size=12, italic=True))
            else:
                for g in s["giocatori"]:
                    righe_giocatori.append(
                        ft.Text(f"• [{g['numero']}] {g['nome']} ({g['ruolo'].upper()}) - Gol: {g['gol']}", size=13)
                    )

            rose_squadre.controls.append(
                ft.Container(
                    content=ft.Column([
                        ft.Text(s["nome"], weight="bold", color="blue", size=16),
                        ft.Divider(),
                        ft.Column(righe_giocatori)
                    ]),
                    padding=15,
                    border=ft.Border(
                        top=ft.BorderSide(1, "grey700"), bottom=ft.BorderSide(1, "grey700"),
                        left=ft.BorderSide(1, "grey700"), right=ft.BorderSide(1, "grey700")
                    ),
                    border_radius=8,
                    width=300
                )
            )

        # 5. Storico dei Match Giocati
        storico_partite.controls = [
            ft.Card(
                content=ft.Container(
                    content=ft.Text(p, size=13, weight="w500"),
                    padding=10
                )
            ) for p in reversed(stato["partite"])
        ]
        
        page.update()

    # --- LOGICA APPLICATIVA ---
    def aggiungere_squadra(e):
        nome_sq = in_sq.value.strip().upper()
        if not nome_sq:
            mostra_messaggio("Inserisci un nome valido!")
            return
        if any(s["nome"] == nome_sq for s in stato["squadre"]):
            mostra_messaggio("Questa squadra esiste già!")
            return

        stato["squadre"].append({
            "nome": nome_sq, "punti": 0, "gol_fatti": 0, "gol_subiti": 0, "giocatori": []
        })
        in_sq.value = ""
        salva_dati()
        aggiorna_tutto()
        mostra_messaggio(f"Squadra '{nome_sq}' aggiunta!", "green")

    def aggiungi_giocatore(e):
        if not dd_sq.value or not in_gio.value.strip():
            mostra_messaggio("Compila i campi obbligatori!")
            return

        nome_g = in_gio.value.strip().upper() 
        num_g = in_num.value.strip() or "?"
        ruolo_g = dd_ruolo.value or "N.D."

        for s in stato["squadre"]:
            if s["nome"] == dd_sq.value:
                if any(g["nome"] == nome_g for g in s["giocatori"]):
                    mostra_messaggio("Giocatore già presente!")
                    return
                s["giocatori"].append({
                    "nome": nome_g, "numero": num_g, "ruolo": ruolo_g, "gol": 0
                })
                break

        in_gio.value = ""
        in_num.value = ""
        dd_ruolo.value = None
        salva_dati()
        aggiorna_tutto()
        mostra_messaggio(f"Giocatore {nome_g} aggiunto!", "green")

    def registra_partita(e):
        if not dd_casa.value or not dd_trasf.value or dd_casa.value == dd_trasf.value:
            mostra_messaggio("Seleziona due squadre differenti!")
            return
        
        try:
            gc = int(gol_c.value.strip() or 0)
            gt = int(gol_t.value.strip() or 0)
        except ValueError:
            mostra_messaggio("Gol inseriti non validi!")
            return

        s_c = next(s for s in stato["squadre"] if s["nome"] == dd_casa.value)
        s_t = next(s for s in stato["squadre"] if s["nome"] == dd_trasf.value)

        # Calcolo Punti Classifica
        if gc > gt: s_c["punti"] += 3
        elif gt > gc: s_t["punti"] += 3
        else:
            s_c["punti"] += 1
            s_t["punti"] += 1

        s_c["gol_fatti"] += gc; s_c["gol_subiti"] += gt
        s_t["gol_fatti"] += gt; s_t["gol_subiti"] += gc

        # Gestione Marcatori Intelligente (Previene i crash)
        testo_marcatori = in_marcatori.value.strip()
        if testo_marcatori:
            elementi = [el.strip() for el in testo_marcatori.split(",") if el.strip()]
            for elem in elementi:
                match = re.search(r"(.+?)\s+(\d+)$", elem)
                if match:
                    cognome_g = match.group(1).strip().upper()
                    gol_g = int(match.group(2))
                else:
                    cognome_g = elem.strip().upper()
                    gol_g = 1
                
                trovato = False
                # Cerca il giocatore tra le due squadre del match
                for sq in (s_c, s_t):
                    for gio in sq["giocatori"]:
                        if gio["nome"] == cognome_g:
                            gio["gol"] += gol_g
                            trovato = True
                            break
                    if trovato: break
                
                # Se il marcatore non esiste in nessuna delle due rose, lo assegna alla squadra di Casa di default
                if not trovato:
                    s_c["giocatori"].append({
                        "nome": cognome_g, "numero": "?", "ruolo": "N.D.", "gol": gol_g
                    })

        info_match = f"⚽ {s_c['nome']}  {gc} - {gt}  {s_t['nome']}"
        if testo_marcatori: info_match += f" | Marcatori: {testo_marcatori.upper()}"
        
        stato["partite"].append(info_match)
        gol_c.value = ""; gol_t.value = ""; in_marcatori.value = ""
        dd_casa.value = None; dd_trasf.value = None
        
        salva_dati()
        aggiorna_tutto()
        mostra_messaggio("Partita salvata con successo!", "green")

    def elimina_squadra_selezionata(e):
        if not dd_elimina_squadra.value:
            mostra_messaggio("Seleziona prima una squadra da rimuovere!")
            return
        
        nome_da_rimuovere = dd_elimina_squadra.value
        stato["squadre"] = [s for s in stato["squadre"] if s["nome"] != nome_da_rimuovere]
        
        dd_elimina_squadra.value = None
        salva_dati()
        aggiorna_tutto()
        mostra_messaggio(f"Squadra {nome_da_rimuovere} eliminata definitivamente!", "blue")

    def reset_totale_torneo(e):
        def conferma_reset(ce):
            nonlocal stato
            stato = {"squadre": [], "partite": []}
            salva_dati()
            dialogo_conferma.open = False
            aggiorna_tutto()
            mostra_messaggio("Torneo azzerato con successo!", "blue")

        def annulla_reset(ce):
            dialogo_conferma.open = False
            page.update()

        dialogo_conferma = ft.AlertDialog(
            title=ft.Text("Conferma Reset Totale"),
            content=ft.Text("Sei sicuro di voler cancellare tutte le squadre, le rose e lo storico partite? L'azione è irreversibile."),
            actions=[
                ft.TextButton("Annulla", on_click=annulla_reset),
                ft.TextButton("Sì, Cancella Tutto", on_click=conferma_reset),
            ]
        )
        page.overlay.append(dialogo_conferma)
        dialogo_conferma.open = True
        page.update()

    # --- PANNELLI ---
    panel_home = ft.Column([
        ft.Text("📊 CLASSIFICHE TORNEO", size=20, weight="bold"),
        ft.Row([
            ft.Column([ft.Text("Classifica Squadre", weight="bold"), tabella_classifica]),
            ft.Column([ft.Text("Classifica Marcatori", weight="bold"), tabella_marcatori]),
        ], vertical_alignment=ft.CrossAxisAlignment.START, spacing=20),
        ft.Divider(),
        ft.Text("📝 STORICO MATCH", size=18, weight="bold"),
        storico_partite
    ], visible=True)

    panel_gestione = ft.Column([
        ft.Text("🔧 PANNELLO DI CONFIGURAZIONE", size=20, weight="bold"),
        ft.Text("1. Aggiungi Squadra", weight="bold"),
        ft.Row([in_sq, ft.ElevatedButton("Salva Team", on_click=aggiungere_squadra)]),
        ft.Divider(),
        ft.Text("2. Aggiungi Giocatore", weight="bold"),
        ft.Row([dd_sq, in_gio, in_num, dd_ruolo]),
        ft.Row([ft.ElevatedButton("Salva Giocatore", on_click=aggiungi_giocatore)]),
        ft.Divider(),
        ft.Text("3. Registra Partita", weight="bold"),
        ft.Row([dd_casa, gol_c, ft.Text("VS"), gol_t, dd_trasf]),
        ft.Row([in_marcatori]),
        ft.Row([ft.ElevatedButton("Registra Match", on_click=registra_partita, bgcolor="blue", color="white")]),
        ft.Divider(),
        ft.Text("⚠️ AZIONI DI PULIZIA DATI", size=16, weight="bold", color="red"),
        ft.Row([
            dd_elimina_squadra,
            ft.ElevatedButton("Elimina Squadra", on_click=elimina_squadra_selezionata, bgcolor="red800", color="white")
        ], spacing=15),
        ft.Container(height=10),
        ft.Row([
            ft.ElevatedButton("🔄 RESET GENERALE TORNEO", on_click=reset_totale_torneo, bgcolor="red", color="white")
        ])
    ], visible=False)

    panel_rose = ft.Column([
        ft.Text("📋 FORMAZIONI E DETTAGLI ROSE", size=20, weight="bold"),
        ft.Divider(),
        rose_squadre
    ], visible=False)

    # --- BOTTONI NAVIGAZIONE ---
    def mostra_classifiche(e):
        panel_home.visible = True; panel_gestione.visible = False; panel_rose.visible = False
        page.update()

    def mostra_gestione(e):
        panel_home.visible = False; panel_gestione.visible = True; panel_rose.visible = False
        page.update()

    def mostra_rose(e):
        panel_home.visible = False; panel_gestione.visible = False; panel_rose.visible = True
        page.update()

    bottoni_navigazione = ft.Row([
        ft.ElevatedButton("Classifiche", on_click=mostra_classifiche),
        ft.ElevatedButton("Gestione", on_click=mostra_gestione),
        ft.ElevatedButton("Rose Squadre", on_click=mostra_rose),
    ], spacing=10, alignment=ft.MainAxisAlignment.CENTER)

    carica_dati()
    
    page.add(
        ft.Text("⚽ CALCETTO MANAGER v2.0", size=24, weight="bold"),
        ft.Divider(),
        bottoni_navigazione,
        ft.Divider(),
        panel_home,
        panel_gestione,
        panel_rose
    )
    
    aggiorna_tutto()

if __name__ == "__main__":
    ft.run(main)