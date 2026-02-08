import os
import tkinter as tk
from tkinter import ttk, messagebox
from bs4 import BeautifulSoup

# --- CONFIGURAZIONE ---
CARTELLA_DATI = "dati_metro"

class SmartSearchCombobox(ttk.Combobox):
    """
    Combobox ottimizzata per la ricerca.
    Non interrompe la digitazione e gestisce meglio il focus.
    """
    def __init__(self, parent, complete_values=None, **kwargs):
        super().__init__(parent, **kwargs)
        self.complete_values = complete_values or []
        self.bind('<KeyRelease>', self.on_keyrelease)
        
    def set_list(self, values_list):
        """Imposta la lista base e pulisce il campo"""
        self.complete_values = sorted(list(set(values_list)))
        self['values'] = self.complete_values
        self.set('') 

    def on_keyrelease(self, event):
        # Ignora tasti di navigazione per permettere di scorrere la lista
        if event.keysym in ('Up', 'Down', 'Left', 'Right', 'Return', 'Tab', 'Escape'):
            return

        value = self.get()
        
        if value == '':
            self['values'] = self.complete_values
        else:
            # Filtra la lista
            filtered_data = [item for item in self.complete_values if value.lower() in item.lower()]
            self['values'] = filtered_data
            
            # Apre la tendina se ci sono risultati, ma senza rubare il focus totale
            if filtered_data:
                # Questo trucco apre la tendina senza selezionare il primo elemento
                # evitando il problema del "scrivo una lettera e si blocca"
                if not self.tk.call('ttk::combobox::PopdownWindow', self): 
                    self.event_generate('<Down>')

class MetroAnalyzerV4:
    def __init__(self, root):
        self.root = root
        self.root.title("Metrò Lotta Analyzer")
        self.root.geometry("850x700")
        
        # Database
        self.db = {} 
        
        # Stile
        style = ttk.Style()
        style.theme_use('clam')
        
        # Frame Principale
        main = tk.Frame(root, padx=20, pady=20, bg="#f0f0f0")
        main.pack(fill="both", expand=True)

        # 1. Classe
        tk.Label(main, text="1. Classe Allenatore:", bg="#f0f0f0", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.cb_class = SmartSearchCombobox(main, width=60)
        self.cb_class.pack(fill="x", pady=(0, 10))
        self.cb_class.bind("<<ComboboxSelected>>", self.update_trainers)

        # 2. Allenatore
        tk.Label(main, text="2. Nome Allenatore (Cerca qui):", bg="#f0f0f0", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.cb_trainer = SmartSearchCombobox(main, width=60)
        self.cb_trainer.pack(fill="x", pady=(0, 10))
        self.cb_trainer.bind("<<ComboboxSelected>>", self.update_pokemons)

        # 3. Pokemon
        tk.Label(main, text="3. Pokémon Avversario (Cerca qui):", bg="#f0f0f0", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        self.cb_pokemon = SmartSearchCombobox(main, width=60)
        self.cb_pokemon.pack(fill="x", pady=(0, 15))
        self.cb_pokemon.bind("<<ComboboxSelected>>", self.show_data)
        self.cb_pokemon.bind("<Return>", self.show_data)

        # 4. Box Risultati
        self.result_box = tk.Text(main, height=20, bg="white", font=("Consolas", 11), 
                                  padx=15, pady=15, relief="flat", highlightthickness=1, highlightbackground="#ccc")
        self.result_box.pack(fill="both", expand=True)
        
        # Colori testo
        self.result_box.tag_config("pkmn", foreground="#c0392b", font=("Segoe UI", 14, "bold")) 
        self.result_box.tag_config("lbl", foreground="#7f8c8d", font=("Segoe UI", 10, "bold"))
        self.result_box.tag_config("val", foreground="#2c3e50", font=("Segoe UI", 11))
        self.result_box.tag_config("move", foreground="#2980b9", font=("Segoe UI", 11, "bold"))

        self.carica_dati()
        
        # Setup iniziale
        if self.db:
            self.cb_class.set_list(list(self.db.keys()))

    def carica_dati(self):
        if not os.path.exists(CARTELLA_DATI):
            os.makedirs(CARTELLA_DATI)
            return

        files = [f for f in os.listdir(CARTELLA_DATI) if f.endswith(('.html', '.htm'))]

        for filename in files:
            # Pulizia nome classe
            nome_classe = filename.replace(".htm", "").replace(".html", "").replace("_", " ")
            if "Elenco Allenatori" in nome_classe:
                nome_classe = nome_classe.split("/")[-1]
            
            self.db[nome_classe] = {}
            path = os.path.join(CARTELLA_DATI, filename)
            
            try:
                with open(path, "r", encoding="utf-8", errors="ignore") as f:
                    soup = BeautifulSoup(f.read(), 'html.parser')

                # Trova tutti gli header (H3) degli allenatori
                headers = soup.find_all('h3')
                
                for header in headers:
                    trainer_name = header.get_text(strip=True).replace("[modifica]", "")
                    
                    # Trova la tabella successiva saltando eventuali paragrafi vuoti
                    table = header.find_next_sibling('table')
                    if table is None or table.name != 'table':
                        sibling = header.find_next_sibling()
                        while sibling:
                            if sibling.name == 'table':
                                table = sibling
                                break
                            if sibling.name == 'h3': break 
                            sibling = sibling.find_next_sibling()

                    if not table: continue
                    if trainer_name not in self.db[nome_classe]:
                        self.db[nome_classe][trainer_name] = {}

                    rows = table.find_all('tr')
                    for row in rows:
                        cells = row.find_all('td')
                        if len(cells) < 5: continue

                        try:
                            # --- PULIZIA HTML AVANZATA ---
                            # Rimuoviamo le etichette nascoste (class="visible-md") PRIMA di leggere il testo
                            # Questo risolve il problema dei ":" e delle parole doppie
                            for cell in cells:
                                for hidden in cell.find_all(class_="visible-md"):
                                    hidden.decompose() # Distrugge l'elemento dall'albero HTML

                            # 1. Nome
                            raw_name = cells[1].get_text(strip=True)
                            
                            # 2. Strumento
                            item_clean = cells[2].get_text(strip=True)
                            
                            # 3. Natura
                            nature_clean = cells[3].get_text(strip=True)
                            
                            # 4. Mosse (La parte critica)
                            # Prendiamo tutto il testo separato da a capo, poi puliamo
                            raw_moves = cells[4].get_text(separator="\n", strip=True)
                            # Dividiamo per righe e rimuoviamo righe vuote o spurie
                            moves_list = [m.strip() for m in raw_moves.split('\n') if len(m.strip()) > 2]
                            # Le prime 4 stringhe valide sono le mosse
                            final_moves = moves_list[:4]

                            # 5. Stats
                            stats_clean = cells[5].get_text(" ", strip=True)
                            stats_clean = stats_clean.replace("A.", "Atk").replace("D.", "Def").replace("V.", "Vel").replace("A.Sp.", "SpA").replace("D.Sp.", "SpD")

                            self.db[nome_classe][trainer_name][raw_name] = {
                                "item": item_clean,
                                "nature": nature_clean,
                                "moves": final_moves,
                                "stats": stats_clean
                            }
                        except Exception:
                            continue

            except Exception as e:
                print(f"Errore su {filename}: {e}")

    def update_trainers(self, event):
        cls = self.cb_class.get()
        if cls in self.db:
            trainers = list(self.db[cls].keys())
            self.cb_trainer.set_list(trainers)
            self.cb_trainer.set('') # Lascia vuoto per permettere la ricerca
            self.cb_pokemon.set('')
            self.cb_trainer.focus_set() # Sposta il focus qui

    def update_pokemons(self, event):
        cls = self.cb_class.get()
        trn = self.cb_trainer.get()
        if cls in self.db and trn in self.db[cls]:
            pokemons = list(self.db[cls][trn].keys())
            self.cb_pokemon.set_list(pokemons)
            self.cb_pokemon.set('') # Lascia vuoto
            self.cb_pokemon.focus_set()

    def show_data(self, event):
        cls = self.cb_class.get()
        trn = self.cb_trainer.get()
        pk = self.cb_pokemon.get()

        self.result_box.config(state="normal") 
        self.result_box.delete(1.0, tk.END)

        if cls in self.db and trn in self.db[cls] and pk in self.db[cls][trn]:
            data = self.db[cls][trn][pk]
            
            self.result_box.insert(tk.END, f"{pk.upper()}\n", "pkmn")
            self.result_box.insert(tk.END, "-"*40 + "\n\n", "val")
            
            self.result_box.insert(tk.END, "STRUMENTO: ", "lbl")
            self.result_box.insert(tk.END, f"{data['item']}\n", "val")
            
            self.result_box.insert(tk.END, "NATURA: ", "lbl")
            self.result_box.insert(tk.END, f"{data['nature']}\n\n", "val")
            
            self.result_box.insert(tk.END, "MOSSE:\n", "lbl")
            for m in data['moves']:
                self.result_box.insert(tk.END, f" • {m}\n", "move")
            
            self.result_box.insert(tk.END, "\nSTATISTICHE:\n", "lbl")
            self.result_box.insert(tk.END, f"{data['stats']}", "val")
        
        self.result_box.config(state="disabled")

if __name__ == "__main__":
    root = tk.Tk()
    try:
        from ctypes import windll
        windll.shcore.SetProcessDpiAwareness(1)
    except:
        pass
    app = MetroAnalyzerV4(root)
    root.mainloop()