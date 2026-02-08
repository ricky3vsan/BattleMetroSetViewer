import json
import os
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import math

# ================= CONFIGURAZIONE =================
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMG_POKEDEX_DIR = os.path.join(BASE_DIR, 'images', 'pokedex')
IMG_ITEMS_DIR = os.path.join(BASE_DIR, 'images', 'items')

# ================= DATI GEN 5 (BW/BW2) =================

# Tabella Nature (Universale)
NATURES = {
    "Hardy": {"name": "Ardita", "inc": None, "dec": None},
    "Lonely": {"name": "Schiva", "inc": "Atk", "dec": "Def"},
    "Brave": {"name": "Audace", "inc": "Atk", "dec": "Spe"},
    "Adamant": {"name": "Decisa", "inc": "Atk", "dec": "SpA"},
    "Naughty": {"name": "Birbona", "inc": "Atk", "dec": "SpD"},
    "Bold": {"name": "Sicura", "inc": "Def", "dec": "Atk"},
    "Docile": {"name": "Docile", "inc": None, "dec": None},
    "Relaxed": {"name": "Placida", "inc": "Def", "dec": "Spe"},
    "Impish": {"name": "Scaltra", "inc": "Def", "dec": "SpA"},
    "Lax": {"name": "Fiacca", "inc": "Def", "dec": "SpD"},
    "Timid": {"name": "Timida", "inc": "Spe", "dec": "Atk"},
    "Hasty": {"name": "Lesta", "inc": "Spe", "dec": "Def"},
    "Serious": {"name": "Seria", "inc": None, "dec": None},
    "Jolly": {"name": "Allegra", "inc": "Spe", "dec": "SpA"},
    "Naive": {"name": "Ingenua", "inc": "Spe", "dec": "SpD"},
    "Modest": {"name": "Modesta", "inc": "SpA", "dec": "Atk"},
    "Mild": {"name": "Mite", "inc": "SpA", "dec": "Def"},
    "Quiet": {"name": "Quieta", "inc": "SpA", "dec": "Spe"},
    "Bashful": {"name": "Ritrosa", "inc": None, "dec": None},
    "Rash": {"name": "Ardente", "inc": "SpA", "dec": "SpD"},
    "Calm": {"name": "Calma", "inc": "SpD", "dec": "Atk"},
    "Gentle": {"name": "Gentile", "inc": "SpD", "dec": "Def"},
    "Sassy": {"name": "Vivace", "inc": "SpD", "dec": "Spe"},
    "Careful": {"name": "Cauta", "inc": "SpD", "dec": "SpA"},
    "Quirky": {"name": "Bizzarra", "inc": None, "dec": None},
}

# Traduzioni Classi (Gen 5)
CLASS_TRANSLATION = {
    "Ace Trainer": "Fantallenatore",
    "Artist": "Artista",
    "Backpacker": "Giramondo",
    "Baker": "Panettiera",
    "Battle Girl": "Combat Girl",
    "Biker": "Centauro",
    "Black Belt": "Cinturanera",
    "Clerk": "Affarista/Segretaria", 
    "Cyclist": "Ciclista",
    "Depot Agent": "Ferroviario",
    "Doctor": "Medico",
    "Fisherman": "Pescatore",
    "Gentleman": "Gentiluomo",
    "Harlequin": "Buffone",
    "Hiker": "Avventuriero",
    "Janitor": "Netturbino",
    "Lady": "Lady",
    "Lass": "Pupa",
    "Maid": "Domestica",
    "Musician": "Musicista",
    "Nurse": "Infermiera",
    "Nursery Aide": "Maestrina",
    "Parasol Lady": "Ombrellina",
    "Pilot": "Pilota",
    "Pokefan": "PokéFan",
    "Pokémon Breeder": "Allevapokémon",
    "Policeman": "Guardia",
    "Preschooler": "Bimbo/Bimba",
    "Psychic": "Psiche",
    "Rich Boy": "Elegantone",
    "Roughneck": "Zuccapelata",
    "School Kid": "Scolaro",
    "Scientist": "Scienziato",
    "Socialite": "Madame",
    "Subway Boss": "Capo Metrò",
    "Veteran": "Veterano",
    "Waiter": "Cameriere",
    "Waitress": "Cameriera",
    "Worker": "Lavoratore",
    "Youngster": "Bullo"
}

# ================= DATA MANAGER =================
class DataManager:
    def __init__(self):
        self.raw_mapping = {}
        self.pools = {}
        self.sets = {}
        self.pokedex = {}
        self.items = {}
        
        self.poke_name_to_id = {}
        self.item_name_to_id = {}
        self.matchup_cache = {}
        
        self.load_data()

    def load_data(self):
        try:
            with open(os.path.join(BASE_DIR, 'mappatura_allenatori.json'), encoding='utf-8') as f:
                self.raw_mapping = json.load(f)
            
            with open(os.path.join(BASE_DIR, 'tabella_pools.json'), encoding='utf-8') as f:
                pools_list = json.load(f)
                self.pools = {str(p['pool_id']): p['set_ids'] for p in pools_list}

            with open(os.path.join(BASE_DIR, 'tabella_sets.json'), encoding='utf-8') as f:
                sets_list = json.load(f)
                self.sets = {str(s['id_smogon']): s for s in sets_list}

            with open(os.path.join(BASE_DIR, 'tabella_pokemon.json'), encoding='utf-8') as f:
                pokedex_list = json.load(f)
                self.pokedex = {p['id']: p for p in pokedex_list}
                self.poke_name_to_id = {p['name']: p['id'] for p in pokedex_list}

            with open(os.path.join(BASE_DIR, 'tabella_strumenti.json'), encoding='utf-8') as f:
                items_list = json.load(f)
                self.items = {i['id']: i for i in items_list}
                self.item_name_to_id = {i['name']: i['id'] for i in items_list}

        except FileNotFoundError as e:
            messagebox.showerror("Errore File", f"File mancante: {e.filename}")
            exit()

    def get_classes_list(self):
        """
        Ritorna la lista completa delle classi dal file JSON, traducendole se possibile.
        Se una classe non ha traduzione, usa la chiave originale inglese.
        """
        labels = []
        for key in self.raw_mapping.keys():
            # Cerca traduzione esatta o parziale
            translated = key
            
            # Priorità al match esatto
            if key in CLASS_TRANSLATION:
                translated = CLASS_TRANSLATION[key]
            else:
                # Fallback parziale (es. "Clerk (F)" -> "Affarista/Segretaria")
                for eng, ita in CLASS_TRANSLATION.items():
                    if eng in key:
                        translated = ita
                        break
            
            # (Nome Visualizzato, Chiave JSON Reale)
            labels.append((translated, key))
        
        # Ordina alfabeticamente per nome italiano
        return sorted(labels, key=lambda x: x[0])

    def get_grouped_trainers(self, class_key):
        """
        Raggruppa gli allenatori della stessa classe che hanno la STESSA pool.
        Ritorna: [(Etichetta Gruppo, PoolID), ...]
        """
        trainers_list = self.raw_mapping.get(class_key, [])
        
        # Dizionario di appoggio: PoolID -> Lista di Nomi
        pool_groups = {}
        
        for t in trainers_list:
            # Usa il nome italiano se presente, altrimenti inglese
            name = t.get('it', t.get('en'))
            pool = t.get('pool')
            
            if not pool: continue
            
            if pool not in pool_groups:
                pool_groups[pool] = []
            pool_groups[pool].append(name)
            
        # Crea la lista finale formattata
        result = []
        for pid, names in pool_groups.items():
            # Ordina i nomi e uniscili con la virgola
            sorted_names = sorted(names)
            label = ", ".join(sorted_names)
            
            # Tronca se troppo lunga per la UI (opzionale, ma consigliato)
            if len(label) > 80:
                label = label[:77] + "..."
                
            result.append((label, pid))
            
        # Ordina la lista per il primo nome del gruppo
        return sorted(result, key=lambda x: x[0])

    def get_sets_for_pool(self, pool_id):
        set_ids = self.pools.get(pool_id, [])
        result = []
        for sid in set_ids:
            s_data = self.sets.get(str(sid))
            if s_data:
                result.append(s_data)
        return result

    def get_matchups(self, pokemon_name):
        """Calcolo Debolezze/Resistenze GEN 5 (No Fairy, Steel resiste Dark/Ghost)"""
        pid = self.poke_name_to_id.get(pokemon_name)
        if not pid: return {}
        
        types = self.pokedex[pid]['type']
        
        # --- TABELLA TIPI GEN 5 ---
        # 2.0 = Super Efficace, 0.5 = Non molto, 0.0 = Nullo
        
        ATTACKER_VS_DEFENDER = {
            "Normal":   {"Rock": 0.5, "Steel": 0.5, "Ghost": 0.0},
            "Fire":     {"Fire": 0.5, "Water": 0.5, "Grass": 2.0, "Ice": 2.0, "Bug": 2.0, "Rock": 0.5, "Dragon": 0.5, "Steel": 2.0},
            "Water":    {"Fire": 2.0, "Water": 0.5, "Grass": 0.5, "Ground": 2.0, "Rock": 2.0, "Dragon": 0.5},
            "Electric": {"Water": 2.0, "Electric": 0.5, "Grass": 0.5, "Ground": 0.0, "Flying": 2.0, "Dragon": 0.5},
            "Grass":    {"Fire": 0.5, "Water": 2.0, "Grass": 0.5, "Poison": 0.5, "Ground": 2.0, "Flying": 0.5, "Bug": 0.5, "Rock": 2.0, "Dragon": 0.5, "Steel": 0.5},
            "Ice":      {"Fire": 0.5, "Water": 0.5, "Grass": 2.0, "Ice": 0.5, "Ground": 2.0, "Flying": 2.0, "Dragon": 2.0, "Steel": 0.5},
            "Fighting": {"Normal": 2.0, "Ice": 2.0, "Poison": 0.5, "Flying": 0.5, "Psychic": 0.5, "Bug": 0.5, "Rock": 2.0, "Ghost": 0.0, "Dark": 2.0, "Steel": 2.0},
            "Poison":   {"Grass": 2.0, "Poison": 0.5, "Ground": 0.5, "Rock": 0.5, "Ghost": 0.5, "Steel": 0.0},
            "Ground":   {"Fire": 2.0, "Electric": 2.0, "Grass": 0.5, "Poison": 2.0, "Flying": 0.0, "Bug": 0.5, "Rock": 2.0, "Steel": 2.0},
            "Flying":   {"Electric": 0.5, "Grass": 2.0, "Fighting": 2.0, "Bug": 2.0, "Rock": 0.5, "Steel": 0.5},
            "Psychic":  {"Fighting": 2.0, "Poison": 2.0, "Psychic": 0.5, "Dark": 0.0, "Steel": 0.5},
            "Bug":      {"Fire": 0.5, "Grass": 2.0, "Fighting": 0.5, "Poison": 0.5, "Flying": 0.5, "Psychic": 2.0, "Ghost": 0.5, "Dark": 2.0, "Steel": 0.5},
            "Rock":     {"Fire": 2.0, "Ice": 2.0, "Fighting": 0.5, "Ground": 0.5, "Flying": 2.0, "Bug": 2.0, "Steel": 0.5},
            "Ghost":    {"Normal": 0.0, "Psychic": 2.0, "Ghost": 2.0, "Dark": 0.5, "Steel": 0.5}, # Steel resiste Ghost in Gen 5
            "Dragon":   {"Dragon": 2.0, "Steel": 0.5},
            "Dark":     {"Fighting": 0.5, "Psychic": 2.0, "Ghost": 2.0, "Dark": 0.5, "Steel": 0.5}, # Steel resiste Dark in Gen 5
            "Steel":    {"Fire": 0.5, "Water": 0.5, "Electric": 0.5, "Ice": 2.0, "Rock": 2.0, "Steel": 0.5}
        }

        # Calcolo moltiplicatori
        results = {}
        all_types = sorted(ATTACKER_VS_DEFENDER.keys())

        for atk in all_types:
            mult = 1.0
            for def_t in types:
                # Default 1.0 se non specificato
                mod = ATTACKER_VS_DEFENDER[atk].get(def_t, 1.0)
                mult *= mod
            
            results[atk] = mult
            
        return results

    def get_stats(self, pokemon_name, nature_name, evs_list, iv=31, level=50):
        pid = self.poke_name_to_id.get(pokemon_name)
        if not pid: return {}
        
        base = self.pokedex[pid]['base']
        nat = NATURES.get(nature_name, {"inc": None, "dec": None})
        
        evs = {k: 0 for k in base}
        for s in evs_list:
            if s in evs: evs[s] = 252
            
        stats = {}
        
        if pokemon_name == "Shedinja":
            stats['HP'] = 1
        else:
            stats['HP'] = math.floor(((2 * base['HP'] + iv + (evs['HP']/4)) * level) / 100) + level + 10
            
        for s in ['Atk', 'Def', 'SpA', 'SpD', 'Spe']:
            val = math.floor(((2 * base[s] + iv + (evs[s]/4)) * level) / 100) + 5
            if nat['inc'] == s: val = math.floor(val * 1.1)
            if nat['dec'] == s: val = math.floor(val * 0.9)
            stats[s] = int(val)
            
        return stats

# ================= UI COMPONENTS =================
class AutocompleteCombobox(ttk.Combobox):
    def set_completion_list(self, completion_list):
        self._full_values = sorted(list(completion_list), key=lambda x: x.lower())
        self['values'] = self._full_values
        self.bind('<KeyRelease>', self._on_keyrelease)

    def _on_keyrelease(self, event):
        if event.keysym in ('Up', 'Down', 'Left', 'Right', 'Return'): return
        value = self.get().lower()
        if value == '':
            self['values'] = self._full_values
        else:
            self['values'] = [v for v in self._full_values if value in v.lower()]

class Tooltip:
    def __init__(self, widget, text):
        self.widget = widget
        self.text = text
        self.tip = None
        widget.bind("<Enter>", self.show)
        widget.bind("<Leave>", self.hide)

    def show(self, event=None):
        if not self.text: return
        x, y, _, _ = self.widget.bbox("insert")
        x += self.widget.winfo_rootx() + 25
        y += self.widget.winfo_rooty() + 20
        self.tip = tk.Toplevel(self.widget)
        self.tip.wm_overrideredirect(True)
        self.tip.wm_geometry(f"+{x}+{y}")
        l = tk.Label(self.tip, text=self.text, bg="#ffffe0", relief="solid", borderwidth=1, justify="left", padx=5, pady=2)
        l.pack()

    def hide(self, event=None):
        if self.tip: self.tip.destroy(); self.tip = None

# ================= APP MAIN =================
class MetroLottaApp(tk.Tk):
    def __init__(self, dm):
        super().__init__()
        
        style = ttk.Style(self)
        style.theme_use('clam')
        bg_col = "white"
        
        style.configure("TFrame", background=bg_col)
        style.configure("TLabel", background=bg_col, font=('Segoe UI', 10))
        style.configure("TLabelframe", background=bg_col)
        style.configure("TLabelframe.Label", background=bg_col, font=('Segoe UI', 10, 'bold'))
        style.configure("Search.TLabel", background=bg_col, font=('Segoe UI', 12))
        style.configure("Search.TButton", font=('Segoe UI', 11, 'bold'))
        
        self.configure(background=bg_col)
        self.dm = dm
        self.icon_cache = {}
        
        self.current_class_key = None
        self.current_pool_id = None
        self.trainer_pool_map = {}
        
        self.title("Battle Subway Set Viewer (Gen 5)")
        self.geometry("1300x900")
        
        self.create_ui()

    def create_ui(self):
        # Search Bar
        top_frame = ttk.Frame(self, padding=20)
        top_frame.pack(fill=tk.X)
        
        top_frame.columnconfigure(1, weight=1)
        top_frame.columnconfigure(3, weight=2)
        top_frame.columnconfigure(5, weight=1)
        
        # 1. Classe
        ttk.Label(top_frame, text="Classe:", style="Search.TLabel").grid(row=0, column=0, sticky="w")
        self.cb_class = AutocompleteCombobox(top_frame, font=('Segoe UI', 12))
        self.cb_class.grid(row=0, column=1, sticky="ew", padx=(5, 15))
        
        # Carica Classi (Label Ita, Key Json)
        classes_data = self.dm.get_classes_list()
        # Mappa Label -> Key
        self.class_map = {label: key for label, key in classes_data}
        self.cb_class.set_completion_list(self.class_map.keys())
        self.cb_class.bind("<<ComboboxSelected>>", self.on_class_select)
        
        # 2. Allenatore (Raggruppato)
        ttk.Label(top_frame, text="Allenatore:", style="Search.TLabel").grid(row=0, column=2, sticky="w")
        self.cb_trainer = AutocompleteCombobox(top_frame, font=('Segoe UI', 12))
        self.cb_trainer.grid(row=0, column=3, sticky="ew", padx=(5, 15))
        self.cb_trainer.bind("<<ComboboxSelected>>", self.on_trainer_select)
        
        # 3. Pokemon
        ttk.Label(top_frame, text="Pokémon:", style="Search.TLabel").grid(row=0, column=4, sticky="w")
        self.cb_poke = AutocompleteCombobox(top_frame, font=('Segoe UI', 12))
        self.cb_poke.set_completion_list(self.dm.poke_name_to_id.keys())
        self.cb_poke.grid(row=0, column=5, sticky="ew", padx=(5, 15))
        
        # 4. Button
        btn = ttk.Button(top_frame, text="CERCA", style="Search.TButton", command=self.do_search)
        btn.grid(row=0, column=6, ipady=5, padx=5)
        
        ttk.Separator(self, orient="horizontal").pack(fill=tk.X, padx=10)

        # Results
        res_frame = ttk.Frame(self)
        res_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        self.canvas = tk.Canvas(res_frame, bg="white", highlightthickness=0)
        scr = ttk.Scrollbar(res_frame, orient="vertical", command=self.canvas.yview)
        self.scroll_frame = ttk.Frame(self.canvas)
        
        self.scroll_frame.bind("<Configure>", lambda e: self.canvas.configure(scrollregion=self.canvas.bbox("all")))
        self.canvas.create_window((0,0), window=self.scroll_frame, anchor="nw")
        self.canvas.configure(yscrollcommand=scr.set)
        
        self.canvas.pack(side="left", fill="both", expand=True)
        scr.pack(side="right", fill="y")
        self.canvas.bind_all("<MouseWheel>", lambda e: self.canvas.yview_scroll(int(-1*(e.delta/120)), "units"))

    def on_class_select(self, event):
        label = self.cb_class.get()
        key = self.class_map.get(label)
        if not key: return
        
        self.current_class_key = key
        
        # Reset
        self.cb_trainer.set('')
        self.cb_poke.set('')
        
        # Carica Allenatori RAGGRUPPATI per Pool
        # trainers_grouped è una lista di (LabelString, PoolID)
        trainers_grouped = self.dm.get_grouped_trainers(key)
        
        self.trainer_pool_map = {label: pid for label, pid in trainers_grouped}
        self.cb_trainer.set_completion_list(self.trainer_pool_map.keys())

    def on_trainer_select(self, event):
        label = self.cb_trainer.get()
        pool = self.trainer_pool_map.get(label)
        self.current_pool_id = pool
        
        self.cb_poke.set('')
        if pool:
            sets = self.dm.get_sets_for_pool(pool)
            pokes = sorted(list(set(s['pokemon'] for s in sets)))
            self.cb_poke.set_completion_list(pokes)

    def do_search(self):
        for w in self.scroll_frame.winfo_children(): w.destroy()
        
        # Logica Fallback se l'utente scrive a mano
        if not self.current_pool_id:
             name = self.cb_trainer.get()
             if name in self.trainer_pool_map:
                 self.current_pool_id = self.trainer_pool_map[name]
             else:
                 # Prova a cercare se il nome digitato è parte di un gruppo
                 found = False
                 for label, pid in self.trainer_pool_map.items():
                     if name in label: # Match parziale sul gruppo
                         self.current_pool_id = pid
                         found = True
                         break
                 if not found:
                     messagebox.showwarning("Info", "Seleziona una classe e un gruppo allenatori validi.")
                     return

        poke_filter = self.cb_poke.get().lower()
        
        sets = self.dm.get_sets_for_pool(self.current_pool_id)
        count = 0
        
        for s in sets:
            if poke_filter and poke_filter not in s['pokemon'].lower():
                continue
            
            self.draw_card(s)
            count += 1
            
        if count == 0:
            ttk.Label(self.scroll_frame, text="Nessun risultato.", font=('Segoe UI', 12)).pack(pady=20)

    def get_img(self, category, i_id, size=(50,50), scale=None):
        cache_key = f"{category}_{i_id}_{size}_{scale}"
        if cache_key in self.icon_cache: return self.icon_cache[cache_key]
        
        path = ""
        if category == 'poke':
             path = os.path.join(IMG_POKEDEX_DIR, f"{int(i_id):03d}.png")
        elif category == 'item':
             path = os.path.join(IMG_ITEMS_DIR, f"{i_id}.png")
             
        if os.path.exists(path):
            try:
                img = Image.open(path).convert("RGBA")
                if scale:
                    w, h = img.size
                    img = img.resize((int(w*scale), int(h*scale)), Image.Resampling.NEAREST)
                else:
                    img = img.resize(size, Image.Resampling.NEAREST)
                
                photo = ImageTk.PhotoImage(img)
                self.icon_cache[cache_key] = photo
                return photo
            except: pass
        return None

    def draw_card(self, set_data):
        card = ttk.Frame(self.scroll_frame, relief="solid", borderwidth=1)
        card.pack(fill=tk.X, padx=10, pady=5)
        
        card.columnconfigure(1, weight=1)
        card.columnconfigure(2, weight=1)
        card.columnconfigure(3, weight=1)
        card.columnconfigure(4, weight=1)
        
        p_name = set_data['pokemon']
        p_id = self.dm.poke_name_to_id.get(p_name)
        i_name = set_data['item']
        i_id = self.dm.item_name_to_id.get(i_name)
        nature = set_data['nature']
        
        # 1. Image
        if p_id:
            img = self.get_img('poke', p_id, size=(110, 110))
            if img:
                ttk.Label(card, image=img, background="white").grid(row=0, column=0, rowspan=3, padx=10, pady=10)
        
        # 2. Info
        info_f = ttk.Frame(card)
        info_f.grid(row=0, column=1, rowspan=3, sticky="nw", pady=10)
        
        ttk.Label(info_f, text=p_name, font=('Segoe UI', 14, 'bold')).pack(anchor="w")
        
        types = []
        if p_id: types = self.dm.pokedex[p_id]['type']
        ttk.Label(info_f, text=f"Type: {'/'.join(types)}").pack(anchor="w")
        ttk.Label(info_f, text=f"Nature: {nature}").pack(anchor="w")
        
        it_f = ttk.Frame(info_f)
        it_f.pack(anchor="w", pady=5)
        if i_id:
            i_img = self.get_img('item', i_id, scale=2)
            if i_img: ttk.Label(it_f, image=i_img).pack(side="left")
        
        il = ttk.Label(it_f, text=f" {i_name}")
        il.pack(side="left")
        desc = self.dm.items.get(i_id, {}).get('description')
        if desc: Tooltip(il, desc)

        # 3. Moves
        mov_f = ttk.LabelFrame(card, text="Moves")
        mov_f.grid(row=0, column=2, rowspan=3, sticky="ns", padx=5, pady=5)
        for m in set_data['moves']:
            ttk.Label(mov_f, text=f"• {m}").pack(anchor="w")
            
        # 4. Stats
        stat_f = ttk.LabelFrame(card, text="Stats (Lv.50)")
        stat_f.grid(row=0, column=3, rowspan=3, sticky="ns", padx=5, pady=5)
        
        stats = self.dm.get_stats(p_name, nature, set_data.get('evs', []))
        nat_info = NATURES.get(nature, {})
        
        for k in ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe']:
            val = stats.get(k, 0)
            txt = f"{k}: {val}"
            fg = "black"
            font_s = ('Segoe UI', 10)
            
            if k in set_data.get('evs', []):
                txt += " (EV)"
                font_s = ('Segoe UI', 10, 'bold')
                
            if nat_info.get('inc') == k:
                txt += " +"
                fg = "#D32F2F"
            if nat_info.get('dec') == k:
                txt += " -"
                fg = "#1976D2"
                
            ttk.Label(stat_f, text=txt, foreground=fg, font=font_s).pack(anchor="w")
            
        # 5. Matchups (Gen 5)
        matchups = self.dm.get_matchups(p_name)
        
        weaks = sorted([(t, m) for t, m in matchups.items() if m > 1], key=lambda x: x[1], reverse=True)
        resists = sorted([(t, m) for t, m in matchups.items() if m < 1 and m > 0], key=lambda x: x[1])
        immunes = sorted([(t, m) for t, m in matchups.items() if m == 0], key=lambda x: x[0])
        
        if weaks or resists or immunes:
            mat_f = ttk.Frame(card)
            mat_f.grid(row=0, column=4, rowspan=3, sticky="nsew", padx=10, pady=5)
            
            if weaks:
                col = ttk.LabelFrame(mat_f, text="Weakness")
                col.pack(side="left", fill="both", expand=True)
                for t, m in weaks:
                    c = "#B71C1C" if m >= 4 else "#D32F2F"
                    f = ('Segoe UI', 10, 'bold') if m >= 4 else ('Segoe UI', 10)
                    str_m = int(m) if m.is_integer() else m
                    tk.Label(col, text=f"{t} x{str_m}", fg=c, bg="white", font=f).pack(anchor="w")
                    
            if resists:
                col = ttk.LabelFrame(mat_f, text="Resistance")
                col.pack(side="left", fill="both", expand=True)
                for t, m in resists:
                    c = "#004D40" if m <= 0.25 else "#00897B"
                    f = ('Segoe UI', 10, 'bold') if m <= 0.25 else ('Segoe UI', 10)
                    tk.Label(col, text=f"{t} x{m}", fg=c, bg="white", font=f).pack(anchor="w")

            if immunes:
                col = ttk.LabelFrame(mat_f, text="Immunity")
                col.pack(side="left", fill="both", expand=True)
                for t, m in immunes:
                    tk.Label(col, text=t, fg="#212121", bg="white", font=('Segoe UI', 10, 'bold')).pack(anchor="w")

if __name__ == "__main__":
    app = MetroLottaApp(DataManager())
    app.mainloop()