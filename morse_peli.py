import json
import os
import random
import time
from morse_sounds import play_morse_word_sound

# =====================================================================
# MORSE-VASTAVUUDET (Vakio)
# =====================================================================
MORSE_DICT = {
    "A": ".-",
    "B": "-...",
    "C": "-.-.",
    "D": "-..",
    "E": ".",
    "F": "..-.",
    "G": "--.",
    "H": "....",
    "I": "..",
    "J": ".---",
    "K": "-.-",
    "L": ".-..",
    "M": "--",
    "N": "-.",
    "O": "---",
    "P": ".--.",
    "Q": "--.-",
    "R": ".-.",
    "S": "...",
    "T": "-",
    "U": "..-",
    "V": "...-",
    "W": ".--",
    "X": "-..-",
    "Y": "-.--",
    "Z": "--..",
    "Å": ".--.-",
    "Ä": ".-.-",
    "Ö": "---."
}

# Suomen kielen yleisyysjärjestys kirjaimille
# Aloitetaan 10 yleisimmällä: A, I, T, N, E, S, L, O, K, U
LETTER_FREQUENCY = ["A", "I", "T", "N", "E", "S", "L", "K", "O", "U", "Ä", "M", "V", "R", "J", "H", "Y", "P", "D", "Ö", "G", "B", "F", "C", "W", "Å", "Q", "X", "Z"]


# =====================================================================
# MODEL (Tietorakenne, pelilogiikka ja tilastot)
# =====================================================================
class MorseGameModel:

    def __init__(self, words_file="sanat.txt", save_file="morse_save.json"):
        self.words_file = words_file
        self.save_file = save_file  # Tallennoustiedoston polku
        self.word_minlen = 3
        self.word_maxlen = 16
        self.letters_total_count = len(LETTER_FREQUENCY)
        self.all_words = self._load_words()

        # Pelitilanne (oletukset, jos tallennusta ei löydy)
        self.allowed_letters_count = 6
        self.consecutive_correct = 0
        self.required_to_level_up = 6

        # Tilastot: { 'A': {'correct': 0, 'wrong': 0}, ... }
        self.stats = {
            char: {"correct": 0, "wrong": 0} for char in MORSE_DICT.keys()
        }
        self.word_stats = {}
        self.current_word = ""

        # Ladataan vanha pelitilanne heti käynnistyksessä, jos tiedosto on olemassa
        self.load_game()

    def save_game(self):
        """Tallentaa pelitilanteen JSON-tiedostoon."""
        save_data = {
            "allowed_letters_count": self.allowed_letters_count,
            "stats": self.stats,
            "word_stats": self.word_stats
        }
        try:
            with open(self.save_file, "w", encoding="utf-8") as f:
                json.dump(save_data, f, ensure_ascii=False, indent=4)
            print("Pelitilanne tallennettu onnistuneesti.")
        except Exception as e:
            print(f"Virhe tallennuksessa: {e}")

    def load_game(self):
        """Lataa pelitilanteen JSON-tiedostosta, jos se on olemassa."""
        if not os.path.exists(self.save_file):
            return  # Ei tallennustiedostoa, aloitetaan puhtaalta pöydältä

        try:
            with open(self.save_file, "r", encoding="utf-8") as f:
                save_data = json.load(f)
                
            self.allowed_letters_count = save_data.get("allowed_letters_count", 6)
            
            # Päivitetään tilastot varmistaen, ettei mahdollinen JSON-rakenne riko oletuksia
            loaded_stats = save_data.get("stats", {})
            for char, data in loaded_stats.items():
                if char in self.stats:
                    self.stats[char] = data
                    
            self.word_stats = save_data.get("word_stats", {})
            print("Pelitilanne ladattu onnistuneesti.")
        except Exception as e:
            print(f"Virhe tallennuksen latauksessa (aloitetaan alusta): {e}")

    def reset_game(self):
        """Nollaa pelitilanteen, kirjain- ja sanatilastot sekä tallentaa tyhjän tilan."""
        self.allowed_letters_count = 6
        self.consecutive_correct = 0
        
        # Alustetaan kirjaintilastot nollille
        self.stats = {
            char: {"correct": 0, "wrong": 0} for char in MORSE_DICT.keys()
        }
        # Tyhjennetään sanakohtaiset tilastot
        self.word_stats = {}
        
        # Tallennetaan nollattu tilanne tiedostoon
        self.save_game()
        print("Pelitilanne ja tilastot nollattu.")

    def _load_words(self):
        """Lukee sanat tiedostosta, siistii ne isoiksi kirjaimiksi ilman ääkkösiä."""
        if not os.path.exists(self.words_file):
            # Luodaan esimerkkisanat jos tiedostoa ei ole
            default_words = [
                "ISÄ",
                "KUU",
                "KOSKI",
                "KISA",
                "OUTO",
                "SUTI",
                "TALO",
                "VALO"
            ]
            with open(self.words_file, "w", encoding="utf-8") as f:
                f.write("\n".join(default_words))
            return [
                w.upper()
                .strip()
                for w in default_words
            ]

        with open(self.words_file, "r", encoding="utf-8") as f:
            words = []
            for line in f:
                word = (
                    line.strip()
                    .upper()
                )
                if word.isalpha() and self.word_minlen <= len(word) <= self.word_maxlen:
                    words.append(word)
            return words

    def get_allowed_letters(self):
        """Palauttaa tällä hetkellä sallitut kirjaimet listana."""
        return LETTER_FREQUENCY[: self.allowed_letters_count]

    def get_valid_words(self):
        """Palauttaa sanat, jotka koostuvat VAIN sallituista kirjaimista."""
        allowed_set = set(self.get_allowed_letters())
        return [w for w in self.all_words if set(w).issubset(allowed_set)]

    def get_new_word(self):
        """Valitsee uuden sanan sallittujen sanojen joukosta."""
        valid_words = self.get_valid_words()
        if not valid_words:
            # Jos sopivia sanoja ei löydy, palautetaan jokin sana hätävarana
            return (
                random.choice(self.all_words) if self.all_words else "MORSE"
            )

        self.current_word = random.choice(valid_words)
        return self.current_word

    def get_word_in_morse(self):
        """Muuttaa nykyisen sanan morsekoodiksi välilyönneillä erotettuna."""
        return " ".join([MORSE_DICT[char] for char in self.current_word])

    def check_answer(self, user_answer):
        """Tarkistaa vastauksen, päivittää tilastot ja vaikeustason."""
        is_correct = user_answer.strip().upper() == self.current_word

        # Päivitetään kirjaintilastot sanan jokaiselle kirjaimelle
        for char in set(self.current_word):
            if char in self.stats:
                if is_correct:
                    self.stats[char]["correct"] += 1
                else:
                    self.stats[char]["wrong"] += 1

        if is_correct:
            self.consecutive_correct += 1
            # Katsotaan noustaanko tasoa (lisätäänkö kirjain)
            if (
                self.consecutive_correct >= self.required_to_level_up
                and self.allowed_letters_count < len(LETTER_FREQUENCY)
            ):
                self.allowed_letters_count += 1
                self.consecutive_correct = 0  # Nollataan laskuri uutta tasoa varten
                return True, True  # (Oikein, Taso nousi)
            return True, False  # (Oikein, Taso ei noussut)
        else:
            self.consecutive_correct = 0  # Peräkkäiset nollataan virheestä
            return False, False

    def check_answer_detailed(self, user_answer):
        """Vertaa arvausta ja päivittää sekä kirjain- että sanakohtaiset tilastot."""
        guess = user_answer.strip().upper()
        target = self.current_word
        
        # Alustetaan sanakohtainen muisti lennosta, jos sitä ei vielä ole
        if not hasattr(self, 'word_stats'):
            self.word_stats = {}
        if target not in self.word_stats:
            self.word_stats[target] = {"correct": 0, "wrong": 0}

        is_full_correct = (guess == target)
        
        # Päivitetään sanakohtainen muisti
        if is_full_correct:
            self.word_stats[target]["correct"] += 1
        else:
            self.word_stats[target]["wrong"] += 1

        # --- TÄSTÄ ETEENPÄIN ALKUPERÄINEN KIRJAINPISTEYTYS JATKUU ENNALLAAN ---
        max_len = max(len(guess), len(target))
        for i in range(max_len):
            if i < len(target) and i < len(guess):
                char = target[i]
                if guess[i] == target[i]:
                    self.stats[char]["correct"] += 1
                else:
                    self.stats[char]["wrong"] += 1
            elif i < len(target):
                char = target[i]
                self.stats[char]["wrong"] += 1
                
        if is_full_correct:
            self.consecutive_correct += 1
            if self.consecutive_correct >= self.required_to_level_up:
                if self.allowed_letters_count < 26:
                    self.allowed_letters_count += 1
                    self.consecutive_correct = 0
                    return is_full_correct, True
            return is_full_correct, False
        else:
            self.consecutive_correct = 0
            return is_full_correct, False

    def get_new_advanced_word(self):
        random.seed(None)
        allowed_letters = self.get_allowed_letters()
        
        if not hasattr(self, 'word_stats'):
            self.word_stats = {}
        
        valid_words = [w for w in self.all_words if set(w).issubset(allowed_letters)]
        if not valid_words:
            self.current_word = random.choice(self.all_words)
            return

        is_close_to_levelup = self.consecutive_correct >= (self.required_to_level_up - 2)

        best_word = None
        # KORJAUS ALUSTUKSEEN: 
        # Jos loppusuora -> etsitään pienintä (aloitetaan äärettömästä)
        # Jos peruspeli -> etsitään suurinta (aloitetaan miinus-äärettömästä)
        best_score = float('inf') if is_close_to_levelup else -float('inf')

        shuffled_valids = valid_words.copy()
        random.shuffle(shuffled_valids)
        sample_words = random.sample(shuffled_valids, min(len(shuffled_valids), 30))

        for word in sample_words:
            word_score = 0
            for char in word:
                if char not in allowed_letters:
                    word_score += 1.0
                    continue

                correct_count = self.stats[char]["correct"]
                wrong_count = self.stats[char]["wrong"]
                total = correct_count + wrong_count
                
                if total < 4:
                    novelty_score = 0.8 - (total * 0.2)
                else:
                    novelty_score = 0.0

                error_rate = (wrong_count / total) * 0.4 if total > 0 else 0.0
                word_score += (novelty_score + error_rate)

            word_score /= len(word)

            word_history = self.word_stats.get(word, {"correct": 0, "wrong": 0})
            w_correct = word_history["correct"]
            w_wrong = word_history["wrong"]

            if w_wrong > 0:
                word_score += 0.5

            if w_correct > 0:
                word_score -= (w_correct * 0.6)

            # --- KORJATTU JA ÄLYKÄS VALINTASTRATEGIA ---
            if is_close_to_levelup:
                # Loppusuoran haaste: Jos sana on osattu jo hyvin (esim. yli 1 kerta oikein),
                # ohitetaan se, jotta peli ei tarjoa liian helppoja "varmoja nakkeja".
                if w_correct >= 1:
                    continue
                
                # Haastetaan pelaajaa niillä sanoilla, joissa on vielä opeteltavaa (korkeimmat pisteet)
                if word_score > best_score:
                    best_score = word_score
                    best_word = word
            else:
                # Peruspelissä: Etsitään korkeimpia pisteitä (uudet/vaikeat kirjaimet ja virheet)
                if word_score > best_score:
                    best_score = word_score
                    best_word = word

        # Jos kaikki testatut sanat olivatkin jo "loppuun opettuja", napataan satunnainen validi sana
        self.current_word = best_word if best_word else random.choice(valid_words)

# =====================================================================
# VIEW (Käyttöliittymä - nyt konsoli, helppo vaihtaa GUI:ksi)
# =====================================================================
class MorseConsoleView:

    def show_welcome(self, allowed_letters):
        print("\n" + "=" * 40)
        print("      TERVETULOA MORSE-HARJOITTELUUN      ")
        print("=" * 40)
        print(f"Aloitetaan 10 yleisimmällä kirjaimella: {' '.join(allowed_letters)}")
        print("Saat uuden kirjaimen vastaamalla 3 oikein peräkkäin.")
        print("Kirjoita 'lopeta' nähdäksesi tilastot ja sulkeaksesi pelin.")

    def show_question(self, morse_code):
        print("\nKäännä sana suomeksi:")
        print(f"👉  {morse_code}")

    def get_answer(self):
        return input("Vastaus: ")

    def show_result(self, is_correct, correct_word, level_up, next_letter=None):
        if is_correct:
            print("✅ OIKEIN!")
            if level_up and next_letter:
                print(f"🎉 TASO NOUSI! Uusi sallittu kirjain mukana: {next_letter} ('{MORSE_DICT[next_letter]}')")
        else:
            print(f"❌ VÄÄRIN. Oikea sana oli: {correct_word}")

    def show_stats(self, stats):
        print("\n" + "=" * 40)
        print("                TILASTOT                ")
        print("=" * 40)
        print(f"{'Kirjain':<10}{'Oikein':<10}{'Väärin':<10}{'Osaamis-%':<10}")
        print("-" * 40)

        # Näytetään vain ne kirjaimet, joita on kysytty vähintään kerran
        active_stats = {k: v for k, v in stats.items() if (v["correct"] + v["wrong"]) > 0}

        if not active_stats:
            print("Ei vielä pelattujen sanojen tilastoja.")
            return

        # Järjestetään huonoimmin osatuista parhaimpiin
        for char, data in sorted(
            active_stats.items(),
            key=lambda x: (x[1]["correct"] / (x[1]["correct"] + x[1]["wrong"] + 1e-9)),
        ):
            total = data["correct"] + data["wrong"]
            pct = (data["correct"] / total) * 100 if total > 0 else 0
            print(f"{char:<10}{data['correct']:<10}{data['wrong']:<10}{pct:.1f}%")
        print("=" * 40)


# =====================================================================
# CONTROLLER (Sitoo mallin ja näkymän yhteen)
# =====================================================================
class MorseGameController:

    def __init__(self, model, view):
        self.model = model
        self.view = view

    def run(self):
        self.view.show_welcome(self.model.get_allowed_letters())

        while True:
            # Haetaan uusi sana ja näytetään se morsena
            morse_word = self.model.get_new_word()
            self.view.show_question(self.model.get_word_in_morse())
            play_morse_word_sound(self.model.get_word_in_morse())

            # Pyydetään vastaus
            user_input = self.view.get_answer().strip()

            if user_input.lower() == "lopeta":
                self.model.save_game()
                break
                
            # UUSI KOMENTO KONSOLIIN:
            if user_input.lower() == "nollaa":
                self.model.reset_game()
                print("🔄 Tilastot nollattu! Peli alkaa alusta.")
                continue

            # Tarkistetaan vastaus (alkuperäinen logiikka jatkuu...)
            is_correct, level_up = self.model.check_answer(user_input)

            next_letter = None
            if level_up:
                next_letter = self.model.get_allowed_letters()[-1]

            self.view.show_result(
                is_correct, self.model.current_word, level_up, next_letter
            )

        self.view.show_stats(self.model.stats)
        print("\nKiitos pelistä!")


# Ohjelman käynnistys
if __name__ == "__main__":
    model = MorseGameModel("sanat.txt")
    view = MorseConsoleView()
    controller = MorseGameController(model, view)
    controller.run()