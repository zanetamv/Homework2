import requests

# Sdílené hlavičky pro POST requesty - API vyžaduje JSON formát vstupu i výstupu
headers = {
    "accept": "application/json",
    "Content-Type": "application/json",
}

# ── BONUS: stažení číselníku právních forem ──────────────────────
def get_legal_forms():
    # Posíláme POST request na endpoint číselníků, kde filtrujeme pouze právní formy
    # Toto voláme jen jednou na začátku, aby se nám zbytečně neopakoval stejný request
    res = requests.post(
        "https://ares.gov.cz/ekonomicke-subjekty-v-be/rest/ciselniky-nazevniky/vyhledat",
        headers=headers,
        json={"kodCiselniku": "PravniForma", "zdrojCiselniku": "res"},
    )
    # API vrátí seznam číselníků, ale my chceme jen první (a jediný) z nich
    # a z něj seznam všech položek s kódy a názvy
    ciselnik = res.json()["ciselniky"][0]
    return ciselnik["polozkyCiselniku"]

# ── BONUS: vyhledání názvu právní formy podle kódu ───────────────
def find_legal_form(kod, polozky):
    # Procházíme seznam položek číselníku a hledáme shodu s kódem
    for polozka in polozky:
        if polozka["kod"] == kod:
            # nazev je seznam slovníků (pro různé jazyky), bereme první (česky)
            return polozka["nazev"][0]["nazev"]
    # Pokud kód v číselníku nenajdeme, vrátíme výchozí hodnotu
    return "Neznámá právní forma"

# ── Pomocná funkce pro výpis menu ────────────────────────────────
def vypis_menu():
    # Funkce pro výpis menu - voláme ji na více místech, abychom neopakovali kód
    # Pokud bychom chtěli menu změnit, stačí upravit tuto jednu funkci
    print("Napište 'ico'   pokud chcete hledat podle IČO")
    print("Napište 'nazev' pokud chcete hledat podle názvu nebo jeho části")
    print("Napište 'konec' pokud chcete program ukončit")

# ── Pomocná funkce pro rozloučení ────────────────────────────────
def rozlouceni():
    # Voláme ji na všech místech kde uživatel ukončuje program
    # aby byl výpis vždy stejný - stačí upravit na jednom místě
    print()
    print("Děkujeme za používání našeho programu!")
    print("Děkuji mé koučce Marýně za pomoc a asistenci v tomto kurzu.")

# ── Část 1: vyhledávání podle IČO ───────────────────────────────
def search_by_ico(legal_forms):
    # Smyčka umožňuje vyhledat více IČO za sebou bez restartu programu
    while True:
        ico = input("Zadejte IČO subjektu: ")

        # Ověření formátu před odesláním requestu, abychom zbytečně
        # nezatěžovali API nesmyslnými dotazy
        if not ico.isdigit():
            print("Chyba: IČO musí obsahovat pouze číslice.")
        elif len(ico) != 8:
            print(f"Chyba: IČO musí mít přesně 8 číslic (zadali jste {len(ico)}).")
        else:
            # GET request - IČO vkládáme přímo do URL pomocí f-stringu
            res = requests.get(f"https://ares.gov.cz/ekonomicke-subjekty-v-be/rest/ekonomicke-subjekty/{ico}")

            # Ošetření chybových stavů - API vrátí 404 pokud IČO neexistuje
            if res.status_code == 404:
                print(f"Chyba: Subjekt s IČO {ico} nebyl nalezen.")
            elif res.status_code != 200:
                # Jiný neočekávaný stav - vypíšeme kód pro snazší diagnostiku
                print(f"Chyba: Nepodařilo se získat data (kód {res.status_code}).")
            else:
                # Převedeme odpověď na JSON slovník a vypíšeme požadované údaje
                data = res.json()
                print(data["obchodniJmeno"])
                print(data["sidlo"]["textovaAdresa"])
                # Používáme .get() pro případ že právní forma chybí
                pravni_forma = find_legal_form(data.get("pravniForma", ""), legal_forms)
                print(pravni_forma)

        print()
        vypis_menu()
        volba = input("Vaše volba: ").strip().lower()

        if volba == "ico":
            print()
            continue  # Vrátíme se na začátek smyčky a zeptáme se na nové IČO
        elif volba == "nazev":
            print()
            search_by_name(legal_forms)  # Přejdeme na vyhledávání podle názvu
            break  # Po návratu z funkce ukončíme tuto smyčku
        elif volba == "konec":
            rozlouceni()
            break
        else:
            print("Neplatná volba, ukončuji program.")
            rozlouceni()
            break

# ── Část 2 + Bonus: vyhledávání podle názvu ─────────────────────
def search_by_name(legal_forms):
    # Smyčka umožňuje vyhledat více názvů za sebou bez restartu programu
    while True:
        nazev = input("Zadejte název nebo část názvu firmy, kterou chcete vyhledat: ")

        # ── Validace vstupu ──────────────────────────────────────
        # Ošetření prázdného vstupu - strip() odstraní mezery na začátku a konci
        if not nazev.strip():
            print("Chyba: Nezadali jste žádný název.")
            continue

        # Ošetření příliš krátkého vstupu - jednopísmenný dotaz by vrátil příliš mnoho výsledků
        if len(nazev.strip()) < 2:
            print("Chyba: Zadejte alespoň 2 znaky.")
            continue

        # Ošetření příliš dlouhého vstupu - nikdo nepíše název firmy delší než 100 znaků
        if len(nazev) > 100:
            print("Chyba: Zadaný název je příliš dlouhý, maximální délka je 100 znaků.")
            continue

        # POST request - název subjektu posíláme v těle requestu jako JSON
        # Knihovna requests automaticky escapuje vstup, takže JSON injection nehrozí
        res = requests.post(
            "https://ares.gov.cz/ekonomicke-subjekty-v-be/rest/ekonomicke-subjekty/vyhledat",
            headers=headers,
            json={"obchodniJmeno": nazev},
        )
        vysledky = res.json()

        # Pokud API nevrátí pocetCelkem, znamená to že výsledků je příliš mnoho
        # nebo došlo k chybě - v takovém případě vyzveme uživatele k upřesnění
        if "pocetCelkem" not in vysledky:
            print("Příliš mnoho výsledků nebo chyba API. Zkuste zadat konkrétnější název.")
        else:
            print(f"Nalezeno subjektů: {vysledky['pocetCelkem']}")
            for subjekt in vysledky["ekonomickeSubjekty"]:
                jmeno = subjekt["obchodniJmeno"]
                ico_s = subjekt["ico"]
                # Používáme .get() místo přímého přístupu ["pravniForma"], protože
                # někteří subjekty tuto hodnotu nemají - .get() vrátí "" místo chyby
                pravni_forma = find_legal_form(subjekt.get("pravniForma", ""), legal_forms)
                print(f"{jmeno}, {ico_s}, {pravni_forma}")

        print()
        vypis_menu()
        volba = input("Vaše volba: ").strip().lower()

        if volba == "nazev":
            print()
            continue  # Vrátíme se na začátek smyčky a zeptáme se na nový název
        elif volba == "ico":
            print()
            search_by_ico(legal_forms)  # Přejdeme zpět na vyhledávání podle IČO
            break  # Po návratu z funkce ukončíme tuto smyčku
        elif volba == "konec":
            rozlouceni()
            break
        else:
            print("Neplatná volba, ukončuji program.")
            rozlouceni()
            break

# ── Spuštění programu ────────────────────────────────────────────
print("Vítejte v programu pro vyhledávání v obchodním rejstříku!")
print()

# Stáhneme číselník právních forem jen jednou na začátku a předáváme ho funkcím
# aby se zbytečně nevolal API request při každém přepnutí mezi funkcemi
legal_forms = get_legal_forms()

# Úvodní menu - srozumitelné instrukce co má uživatel napsat
# .strip() odstraní náhodné mezery, .lower() zajistí že "ICO" i "ico" bude fungovat
vypis_menu()
volba = input("Vaše volba: ").strip().lower()

if volba == "ico":
    print()
    search_by_ico(legal_forms)
elif volba == "nazev":
    print()
    search_by_name(legal_forms)
elif volba == "konec":
    rozlouceni()
else:
    print("Neplatná volba, ukončuji program.")
    rozlouceni()