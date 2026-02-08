import json
import os
import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import math

# Percorsi base
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
IMG_POKEDEX_DIR = os.path.join(BASE_DIR, 'images', 'pokedex')
IMG_ITEMS_DIR = os.path.join(BASE_DIR, 'images', 'items')

# ================= DATA MANAGER =================
class DataManager:
    def __init__(self):
        self.trainers = {}
        self.pools = {}
        self.sets = {}
        self.pokedex = {}
        self.items = {}
        self.natures = {}
        self.types = {}
        self.matchup_cache = {}

        self.poke_name_to_id = {}
        self.item_name_to_id = {}

        self.load_data()

    def load_data(self):
        try:
            with open(os.path.join(BASE_DIR, 'database_allenatori_finale.json'), encoding='utf-8') as f:
                self.trainers = json.load(f)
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
            with open(os.path.join(BASE_DIR, 'tabella_nature.json'), encoding='utf-8') as f:
                natures_list = json.load(f)
                self.natures = {n['en']: n for n in natures_list}
            with open(os.path.join(BASE_DIR, 'tabella_tipi.json'), encoding='utf-8') as f:
                types_list = json.load(f)
                self.types = {t['name']: t for t in types_list}
        except FileNotFoundError as e:
            messagebox.showerror("Errore File Mancante", f"Impossibile trovare: {e.filename}")
            exit()

    def get_pool_groups(self, subcategory):
        pools_map = {}
        if subcategory in self.trainers:
            for name, pool_id in self.trainers[subcategory].items():
                if pool_id not in pools_map:
                    pools_map[pool_id] = []
                pools_map[pool_id].append(name)
        result = []
        for pool_id, names in pools_map.items():
            label = ", ".join(sorted(names))
            result.append((label, pool_id))
        return sorted(result, key=lambda x: x[0])

    def get_type_matchups(self, pokemon_name):
        if pokemon_name in self.matchup_cache:
            return self.matchup_cache[pokemon_name]
        pid = self.poke_name_to_id.get(pokemon_name)
        if not pid: return {}
        poke_types = self.pokedex[pid]['type']
        multipliers = {}
        for atk_type, data in self.types.items():
            mult = 1.0
            for ptype in poke_types:
                if ptype in data["effective"]: mult *= 2
                elif ptype in data["ineffective"]: mult *= 0.5
                elif ptype in data["no_effect"]: mult *= 0
            multipliers[atk_type] = mult
        self.matchup_cache[pokemon_name] = multipliers
        return multipliers

    def get_stats_at_50(self, pokemon_name, nature_name, evs_list, iv=31):
        pid = self.poke_name_to_id.get(pokemon_name)
        if not pid: return {}
        base_stats = self.pokedex[pid]['base']
        nature_data = self.natures.get(nature_name, {'inc': 'None', 'dec': 'None'})
        ev_dict = {k: 0 for k in base_stats.keys()}
        if evs_list:
            for stat in evs_list:
                if stat in ev_dict: ev_dict[stat] = 252
        stats = {}
        level = 50
        if pokemon_name == "Shedinja": stats['HP'] = 1
        else: stats['HP'] = math.floor(((2 * base_stats['HP'] + iv + (ev_dict['HP'] / 4)) * level) / 100) + level + 10
        for stat in ['Atk', 'Def', 'SpA', 'SpD', 'Spe']:
            val = math.floor(((2 * base_stats[stat] + iv + (ev_dict[stat] / 4)) * level) / 100) + 5
            if nature_data['inc'] == stat: val = math.floor(val * 1.1)
            elif nature_data['dec'] == stat: val = math.floor(val * 0.9)
            stats[stat] = int(val)
        return stats

# ================= AUTOCOMPLETE =================
class AutocompleteCombobox(ttk.Combobox):
    def set_completion_list(self, completion_list):
        self._full_values = sorted(list(completion_list))
        self['values'] = self._full_values
        self.bind('<KeyRelease>', self._on_keyrelease)

    def _on_keyrelease(self, event):
        if event.keysym in ('Up', 'Down', 'Left', 'Right', 'Return'): return
        value = self.get().lower()
        if value == '': self['values'] = self._full_values
        else:
            filtered = [v for v in self._full_values if value in v.lower()]
            self['values'] = filtered

# ================= TOOLTIP =================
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
        label = tk.Label(self.tip, text=self.text, bg="#ffffe0", relief="solid", borderwidth=1, justify="left", padx=4, pady=2)
        label.pack()

    def hide(self, event=None):
        if self.tip:
            self.tip.destroy()
            self.tip = None

# ================= APP =================
class MetroLottaApp(tk.Tk):
    def __init__(self, dm):
        super().__init__()
        
        style = ttk.Style(self)
        style.theme_use('clam')
        
        bg_color = "white"
        style.configure("TFrame", background=bg_color)
        style.configure("TLabel", background=bg_color, font=('Segoe UI', 10))
        style.configure("TLabelframe", background=bg_color)
        style.configure("TLabelframe.Label", background=bg_color, font=('Segoe UI', 10, 'bold'))
        
        style.configure("Search.TLabel", background=bg_color, font=('Segoe UI', 11))
        style.configure("Search.TButton", font=('Segoe UI', 11, 'bold'), padding=5)
        
        self.configure(background=bg_color)
        self.dm = dm
        self.icon_cache = {}
        self.trainer_groups_map = {} 

        self.title("Battle Subway Set Viewer")
        self.geometry("1280x850")

        self.create_widgets()

    def create_widgets(self):
        search_container = ttk.Frame(self, padding=15)
        search_container.pack(fill=tk.X)

        search_container.columnconfigure(1, weight=1)
        search_container.columnconfigure(3, weight=2)
        search_container.columnconfigure(5, weight=1)

        ttk.Label(search_container, text="Classe:", style="Search.TLabel").grid(row=0, column=0, sticky="w", padx=(0, 5))
        self.combo_class = AutocompleteCombobox(search_container, font=('Segoe UI', 11))
        self.combo_class.set_completion_list(self.dm.trainers.keys())
        self.combo_class.grid(row=0, column=1, sticky="ew", padx=5)
        self.combo_class.bind("<<ComboboxSelected>>", self.update_trainer_groups)

        ttk.Label(search_container, text="Allenatore:", style="Search.TLabel").grid(row=0, column=2, sticky="w", padx=(15, 5))
        self.combo_trainer = AutocompleteCombobox(search_container, font=('Segoe UI', 11))
        self.combo_trainer.grid(row=0, column=3, sticky="ew", padx=5)
        self.combo_trainer.bind("<<ComboboxSelected>>", self.update_pool_pokemon)

        ttk.Label(search_container, text="Pokémon:", style="Search.TLabel").grid(row=0, column=4, sticky="w", padx=(15, 5))
        self.combo_pokemon = AutocompleteCombobox(search_container, font=('Segoe UI', 11))
        self.combo_pokemon.set_completion_list(self.dm.poke_name_to_id.keys())
        self.combo_pokemon.grid(row=0, column=5, sticky="ew", padx=5)

        ttk.Button(search_container, text="CERCA", style="Search.TButton", command=self.search_sets).grid(row=0, column=6, padx=(15, 0), ipady=2)
        ttk.Separator(self, orient='horizontal').pack(fill='x', padx=10, pady=5)

        results_area = ttk.Frame(self)
        results_area.pack(fill="both", expand=True, padx=10, pady=5)
        
        self.results_canvas = tk.Canvas(results_area, bg="white", highlightthickness=0)
        scrollbar = ttk.Scrollbar(results_area, orient="vertical", command=self.results_canvas.yview)
        
        self.scrollable_frame = ttk.Frame(self.results_canvas)
        self.scrollable_frame.bind("<Configure>", lambda e: self.results_canvas.configure(scrollregion=self.results_canvas.bbox("all")))

        self.results_canvas.create_window((0, 0), window=self.scrollable_frame, anchor="nw")
        self.results_canvas.configure(yscrollcommand=scrollbar.set)

        self.results_canvas.pack(side="left", fill="both", expand=True)
        scrollbar.pack(side="right", fill="y")
        self.results_canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _on_mousewheel(self, event):
        self.results_canvas.yview_scroll(int(-1*(event.delta/120)), "units")

    def update_trainer_groups(self, event):
        selected_class = self.combo_class.get()
        self.trainer_groups_map = {} 
        self.combo_trainer.set('')
        self.combo_trainer.set_completion_list([])
        self.combo_pokemon.set('')
        self.combo_pokemon.set_completion_list([])

        groups = self.dm.get_pool_groups(selected_class)
        labels = []
        for label, pool_id in groups:
            labels.append(label)
            self.trainer_groups_map[label] = pool_id
        self.combo_trainer.set_completion_list(labels)

    def update_pool_pokemon(self, event=None):
        self.combo_pokemon.set('')
        label = self.combo_trainer.get()
        pool_id = self.trainer_groups_map.get(label)
        if not pool_id: return
        set_ids = self.dm.pools.get(str(pool_id), [])
        pool_pokemon = set()
        for sid in set_ids:
            s = self.dm.sets.get(str(sid))
            if s: pool_pokemon.add(s['pokemon'])
        self.combo_pokemon.set_completion_list(sorted(list(pool_pokemon)))

    def get_image(self, category, item_id, size=None, scale=1):
        """
        Carica immagini. 
        Se 'size' è specificato, forza quella dimensione (NEAREST).
        Se 'scale' è specificato, moltiplica le dimensioni originali.
        """
        if category == 'pokemon':
            path = os.path.join(IMG_POKEDEX_DIR, f"{int(item_id):03d}.png") 
        elif category == 'item':
            path = os.path.join(IMG_ITEMS_DIR, f"{item_id}.png")
        else: return None
        
        # Cache key include size/scale
        key = f"{category}_{item_id}_{size}_{scale}"
        if key in self.icon_cache: return self.icon_cache[key]

        if os.path.exists(path):
            try:
                img = Image.open(path).convert("RGBA")
                
                # Calcolo dimensioni target
                target_w, target_h = img.size
                if size:
                    target_w, target_h = size
                elif scale != 1:
                    target_w = int(target_w * scale)
                    target_h = int(target_h * scale)
                
                # Ridimensionamento pixel-perfect
                img = img.resize((target_w, target_h), Image.Resampling.NEAREST)
                
                photo = ImageTk.PhotoImage(img)
                self.icon_cache[key] = photo
                return photo
            except Exception: return None
        return None

    def search_sets(self):
        for w in self.scrollable_frame.winfo_children(): w.destroy()

        t_group_label = self.combo_trainer.get()
        p_filter = self.combo_pokemon.get().lower()
        pool_id = self.trainer_groups_map.get(t_group_label)
        
        if not pool_id:
            messagebox.showwarning("Dati Mancanti", "Seleziona una Classe e un Allenatore.")
            return

        set_ids = self.dm.pools.get(str(pool_id), [])
        found_count = 0

        for sid in set_ids:
            set_data = self.dm.sets.get(str(sid))
            if not set_data: continue
            if p_filter and p_filter not in set_data['pokemon'].lower(): continue
            self.create_set_card(set_data)
            found_count += 1
        
        if found_count == 0:
            ttk.Label(self.scrollable_frame, text="Nessun set trovato.", font=('Segoe UI', 11)).pack(pady=20)

    def create_set_card(self, set_data):
        card = ttk.Frame(self.scrollable_frame, relief="solid", borderwidth=1)
        card.pack(fill=tk.X, pady=10, padx=10)

        card.columnconfigure(1, weight=1) 
        card.columnconfigure(2, weight=1) 
        card.columnconfigure(3, weight=1) 
        card.columnconfigure(4, weight=1) 

        poke_name = set_data['pokemon']
        poke_id = self.dm.poke_name_to_id.get(poke_name)
        item_name = set_data['item']
        item_id = self.dm.item_name_to_id.get(item_name)
        nature = set_data['nature']

        # COL 0: Image
        if poke_id:
            # Sprite Pokémon 120x120
            img = self.get_image('pokemon', poke_id, size=(120, 120))
            if img:
                lbl = ttk.Label(card, image=img, background="white")
                lbl.image = img
                lbl.grid(row=0, column=0, rowspan=3, padx=15, pady=15)

        # COL 1: Info
        types_str = "???"
        if poke_id: types_str = '/'.join(self.dm.pokedex[poke_id]['type'])
        
        info_frame = ttk.Frame(card)
        info_frame.grid(row=0, column=1, rowspan=3, sticky="nw", pady=10)
        
        ttk.Label(info_frame, text=poke_name, font=('Segoe UI', 14, 'bold')).pack(anchor="w")
        ttk.Label(info_frame, text=f"Type: {types_str}", font=('Segoe UI', 11)).pack(anchor="w")
        ttk.Label(info_frame, text=f"Nature: {nature}", font=('Segoe UI', 11)).pack(anchor="w", pady=(0, 10))

        item_frame = ttk.Frame(info_frame)
        item_frame.pack(anchor="w")
        if item_id:
            # Item scalato 2x (circa 48x48) mantenendo aspect ratio
            item_img = self.get_image('item', item_id, scale=2)
            if item_img:
                il = ttk.Label(item_frame, image=item_img)
                il.image = item_img
                il.pack(side="left")
        ttk.Label(item_frame, text=item_name, font=('Segoe UI', 11)).pack(side="left", padx=5)
        
        desc = self.dm.items.get(item_id, {}).get("description", "")
        if desc: Tooltip(item_frame, desc)

        # COL 2: Moves
        moves_frame = ttk.LabelFrame(card, text="Moves")
        moves_frame.grid(row=0, column=2, rowspan=3, sticky="ns", padx=10, pady=5)
        for m in set_data['moves']:
            ttk.Label(moves_frame, text=f"• {m}", font=('Segoe UI', 11)).pack(anchor="w", pady=1)

        # COL 3: Stats
        stats_frame = ttk.LabelFrame(card, text="Stats (Lv.50)")
        stats_frame.grid(row=0, column=3, rowspan=3, sticky="ns", padx=10, pady=5)
        stats = self.dm.get_stats_at_50(poke_name, nature, set_data.get('evs', []))
        nat_data = self.dm.natures.get(nature, {})

        for k in ['HP', 'Atk', 'Def', 'SpA', 'SpD', 'Spe']:
            val = stats.get(k, 0)
            txt = f"{k}: {val}"
            font_s = ('Segoe UI', 10)
            if k in set_data.get('evs', []):
                txt += " (EV)"
                font_s = ('Segoe UI', 10, 'bold')
            
            fg = "black"
            suffix = ""
            if nat_data.get('inc') == k:
                fg = "#D32F2F" 
                suffix = "+"
            elif nat_data.get('dec') == k:
                fg = "#1976D2"
                suffix = "-"
            
            ttk.Label(stats_frame, text=f"{txt} {suffix}", foreground=fg, font=font_s).pack(anchor="w")

        # COL 4: Matchups
        matchups = self.dm.get_type_matchups(poke_name)
        if matchups:
            weaknesses = [(t, m) for t, m in matchups.items() if m > 1]
            resistances = [(t, m) for t, m in matchups.items() if m < 1 and m > 0]
            immunities = [(t, m) for t, m in matchups.items() if m == 0]
            
            if weaknesses or resistances or immunities:
                matchup_frame = ttk.Frame(card)
                matchup_frame.grid(row=0, column=4, rowspan=3, sticky="nsew", padx=10, pady=5)
                
                if weaknesses:
                    col_w = ttk.LabelFrame(matchup_frame, text="Weakness")
                    col_w.pack(side="left", fill="both", expand=True, padx=2)
                    for t, m in sorted(weaknesses, key=lambda x: x[1], reverse=True):
                        fg_col = "#B71C1C" if m >= 4 else "#D32F2F" 
                        font_w = ('Segoe UI', 10, 'bold') if m >= 4 else ('Segoe UI', 10)
                        tk.Label(col_w, text=f"{t} x{int(m) if m.is_integer() else m}", fg=fg_col, bg="white", font=font_w).pack(anchor="w")

                if resistances:
                    col_r = ttk.LabelFrame(matchup_frame, text="Resistance")
                    col_r.pack(side="left", fill="both", expand=True, padx=2)
                    for t, m in sorted(resistances, key=lambda x: x[1]):
                        fg_col = "#004D40" if m <= 0.25 else "#00897B"
                        font_r = ('Segoe UI', 10, 'bold') if m <= 0.25 else ('Segoe UI', 10)
                        tk.Label(col_r, text=f"{t} x{m}", fg=fg_col, bg="white", font=font_r).pack(anchor="w")

                if immunities:
                    col_i = ttk.LabelFrame(matchup_frame, text="Immunity")
                    col_i.pack(side="left", fill="both", expand=True, padx=2)
                    for t, m in sorted(immunities):
                        tk.Label(col_i, text=f"{t}", fg="#212121", bg="white", font=('Segoe UI', 10, 'bold')).pack(anchor="w")

if __name__ == "__main__":
    dm = DataManager()
    app = MetroLottaApp(dm)
    app.mainloop()