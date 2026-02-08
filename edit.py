import json
import os
from bs4 import BeautifulSoup
import re

# --- CONFIGURAZIONE ---
INPUT_DIR_HTML = 'dati_metro'
FILE_POOLS = 'nuova_tabella_pools.json'
FILE_SETS = 'tabella_sets.json'
FILE_POKEMON = 'tabella_pokemon.json'
OUTPUT_DB = 'database_allenatori_finale.json'
DEBUG_FILE = 'debug_log.txt'

def load_json(filename):
    try:
        with open(filename, 'r', encoding='utf-8') as f:
            return json.load(f)
    except FileNotFoundError:
        print(f"ERRORE: Manca {filename}")
        exit()

def get_pool_signatures():
    pools_data = load_json(FILE_POOLS)
    sets_data = load_json(FILE_SETS)
    pokedex = load_json(FILE_POKEMON)
    
    set_to_poke_name = {str(s['id_smogon']): s['pokemon'] for s in sets_data}
    poke_name_to_id = {p['name']: p['id'] for p in pokedex}

    pool_signatures = {}
    
    for pool in pools_data:
        p_id = pool['pool_id']
        pokemon_ids_in_pool = set()
        
        for s_id in pool['set_ids']:
            s_id_str = str(s_id)
            if s_id_str in set_to_poke_name:
                p_name = set_to_poke_name[s_id_str]
                if p_name in poke_name_to_id:
                    pokemon_ids_in_pool.add(poke_name_to_id[p_name])
        
        pool_signatures[p_id] = {
            "pokemon_ids": pokemon_ids_in_pool,
            "count": len(pokemon_ids_in_pool),
            "smogon_names": pool.get('trainer_names_en', [])
        }
        
    return pool_signatures

def parse_wiki_html(filepath):
    filename = os.path.basename(filepath)
    with open(filepath, 'r', encoding='utf-8', errors='replace') as f:
        soup = BeautifulSoup(f, 'html.parser')

    class_name = re.sub(r'\.html?$', '', filename, flags=re.IGNORECASE).replace("_", " ")
    trainers_found = {}
    
    headlines = soup.find_all(['h3', 'h2'])
    
    for header in headlines:
        trainer_names_raw = header.get_text(strip=True)
        if trainer_names_raw in ["Indice", "Navigazione", "Menu di navigazione", "Collegamenti esterni"]:
            continue
            
        table = header.find_next('table')
        if not table: continue
            
        pokemon_ids = set()
        rows = table.find_all('tr')
        
        for row in rows:
            cells = row.find_all('td')
            if cells:
                sort_val = cells[0].get('data-sort-value')
                if sort_val and sort_val.isdigit():
                    pokemon_ids.add(int(sort_val))
                    continue 

            img = row.find('img')
            if img:
                src = img.get('src', '')
                match = re.search(r'(\d{3,4})MS', src)
                if match:
                    pokemon_ids.add(int(match.group(1)))
        
        if not pokemon_ids: continue

        split_names = re.split(r' e | e, |, ', trainer_names_raw)
        for name in split_names:
            clean_name = name.strip()
            if clean_name:
                trainers_found[clean_name] = list(pokemon_ids)
            
    return class_name, trainers_found

def calculate_match_score(wiki_set, smogon_set):
    """
    Calcola quanto bene la pool di Smogon si adatta alla lista della Wiki.
    Ritorna: (Score, TipoMatch, Differenza)
    """
    if not wiki_set or not smogon_set:
        return 0, "NONE", 9999

    intersection = wiki_set.intersection(smogon_set)
    len_wiki = len(wiki_set)
    len_smogon = len(smogon_set)
    len_inter = len(intersection)

    # 1. Match Esatto
    if wiki_set == smogon_set:
        return 100, "EXACT", 0

    # 2. Wiki è Subset (es. Wiki ha 10 pokemon, tutti presenti nella Pool da 30)
    # È un match fortissimo se la Wiki è piccola.
    if wiki_set.issubset(smogon_set):
        return 90, "SUBSET", len_smogon - len_wiki

    # 3. Wiki è Superset (es. Wiki ha 100 pokemon, include interamente la Pool da 30)
    # Qui dobbiamo stare attenti: la Wiki potrebbe includere PIÙ pool.
    # Preferiamo la pool di Smogon che è coperta al 100% dalla Wiki.
    if smogon_set.issubset(wiki_set):
        # Score basato su quanto la pool è grande. Più è grande e coperta, meglio è.
        return 80, "SUPERSET", len_wiki - len_smogon

    # 4. Overlap (Dati sporchi)
    # Calcola la percentuale di Pokémon di Smogon trovati nella Wiki
    overlap_pct = len_inter / len_smogon if len_smogon > 0 else 0
    if overlap_pct > 0.60: # Almeno il 60% della pool Smogon è presente
        return 50 + (overlap_pct * 10), "OVERLAP", abs(len_wiki - len_smogon)

    return 0, "NONE", 9999

def main():
    print("Analisi Pool in corso...")
    smogon_pools = get_pool_signatures()
    
    if not os.path.exists(INPUT_DIR_HTML): return

    files = [f for f in os.listdir(INPUT_DIR_HTML) if f.lower().endswith(('.htm', '.html'))]
    final_db = {}
    log_lines = []
    
    for filename in files:
        path = os.path.join(INPUT_DIR_HTML, filename)
        class_name, trainers = parse_wiki_html(path)
        
        if not trainers: continue
        if class_name not in final_db: final_db[class_name] = {}
            
        for t_name, t_ids in trainers.items():
            t_set = set(t_ids)
            
            best_pool_id = None
            best_score = -1
            best_type = "NONE"
            best_diff = 9999
            
            # Cerca il miglior match tra tutte le pool
            for pool_id, pool_info in smogon_pools.items():
                s_set = pool_info['pokemon_ids']
                
                score, match_type, diff = calculate_match_score(t_set, s_set)
                
                # Logica di selezione del migliore:
                # Preferisci Score più alto. A parità di score, preferisci minor differenza.
                if score > best_score:
                    best_score = score
                    best_pool_id = pool_id
                    best_type = match_type
                    best_diff = diff
                elif score == best_score and score > 0:
                    if diff < best_diff:
                        best_pool_id = pool_id
                        best_diff = diff
            
            # Assegnazione
            if best_pool_id and best_score > 0:
                final_db[class_name][t_name] = best_pool_id
                
                # Format log
                log_msg = f"[{best_type}] {class_name} -> {t_name}: {best_pool_id} (Wiki:{len(t_set)}, Smogon:{smogon_pools[best_pool_id]['count']})"
                if best_type == "SUPERSET":
                    log_msg += " -> La Wiki include interamente la Pool Smogon."
                elif best_type == "OVERLAP":
                     log_msg += f" -> Match parziale ({best_score:.1f}%)."
                log_lines.append(log_msg)
            else:
                log_lines.append(f"[ERROR] {class_name} -> {t_name}: Nessuna corrispondenza valida. IDs: {len(t_set)}")

    with open(OUTPUT_DB, 'w', encoding='utf-8') as f:
        json.dump(final_db, f, indent=2, ensure_ascii=False)
        
    with open(DEBUG_FILE, 'w', encoding='utf-8') as f:
        f.write("\n".join(log_lines))

    print(f"Database aggiornato! Controlla {DEBUG_FILE} per i dettagli sui Superset.")

if __name__ == "__main__":
    main()