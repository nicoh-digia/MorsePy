import tkinter as tk
from tkinter import ttk
from tkinter import messagebox
from morse_peli import MorseGameModel, MORSE_DICT
from morse_sounds import (play_correct_sound, play_partial_sound, 
                          play_wrong_sound, play_startup_sound, 
                          play_levelup_sound, play_morse_word_sound)

class MorseGraphQLViewAdvanced:
    def __init__(self, root, model):
        self.root = root
        self.model = model
        self.starting_up = True

        self.root.title("Morse-koodi Oppimispeli")
        
        # 1. Piilotetaan ikkuna hetkeksi, jotta se ei välkähdä väärässä näytössä
        self.root.withdraw()
        self.root.update_idletasks() # Päivitetään Tkinterin sisäinen tila
        
        window_width = 950
        window_height = 500
        self.root.minsize(850, 450)
        
        # 2. Haetaan hiiren sijainti Tkinterin omilla sisäänrakennetuilla metodeilla
        mouse_x = self.root.winfo_pointerx()
        mouse_y = self.root.winfo_pointery()

        # Lasketaan ikkunan paikka hiiren ympärille
        start_x = mouse_x
        start_y = mouse_y - (window_height // 2)

        # Varmistetaan etteivät koordinaatit mene negatiivisiksi
        if start_x < 0 and mouse_x >= 0: start_x = 50
        if start_y < 0: start_y = 50

        # Asetetaan paikka ja tuodaan ikkuna takaisin näkyviin
        self.root.geometry(f"{window_width}x{window_height}+{start_x}+{start_y}")
        self.root.deiconify() # Tuodaan ikkuna takaisin ruudulle
        
        # Napataan ikkunan sulkeminen (X-painike) ja ohjataan se omaan metodiin
        self.root.protocol("WM_DELETE_WINDOW", self._on_closing)

        self.root.columnconfigure(0, weight=5, uniform="r1")
        self.root.columnconfigure(1, weight=3, uniform="r1")
        self.root.rowconfigure(0, weight=1)

        self._create_game_frame()
        self._create_stats_frame()
        self._next_round()
        
        # SOITETAAN KÄYNNISTYSÄÄNI TÄSSÄ:
        play_startup_sound()
        self.root.after(6000, self._done_starting_up)
        
        # Päivitetään tilastonäkymä heti alussa, jotta ladatut tiedot näkyvät
        self._update_stats_view()
        
    def _done_starting_up(self):
        self.starting_up = False
        
    def _on_closing(self):
        """Kutsutaan automaattisesti, kun GUI-ikkuna suljetaan ruksista."""
        self.model.save_game() # Tallentaa tilanteen JSON-tiedostoon
        self.root.destroy()    # Sulkee ikkunan ja lopettaa prosessin
        
    def _listen_current_word(self):
        """Hakee mallista parhaillaan aktiivisena olevan morsekoodin ja soittaa sen."""
        current_morse = self.model.get_word_in_morse()
        if current_morse:
            play_morse_word_sound(current_morse)

    def _create_game_frame(self):
        game_frame = ttk.Frame(self.root, padding="20")
        game_frame.grid(row=0, column=0, sticky="nsew")

        # Sallitut kirjaimet
        allowed_str = " ".join(self.model.get_allowed_letters())
        self.lbl_allowed = ttk.Label(game_frame, text=f"Sallitut kirjaimet:\n{allowed_str}", font=("Arial", 11), justify="center")
        self.lbl_allowed.pack(pady=5)

        # --- KORJATTU KOHTA: Morsekoodi ja kaiutinpainike vierekkäin ---
        ttk.Label(game_frame, text="Käännä suomeksi:", font=("Arial", 12, "bold")).pack(pady=5)
        
        # Luodaan alakehys, jotta teksti ja ikoni pysyvät vierekkäin keskitettynä
        morse_container = ttk.Frame(game_frame)
        morse_container.pack(pady=5)

        self.lbl_morse = ttk.Label(
            game_frame, 
            text="",
            foreground="blue",
            font=("Arial", 28, "bold"), # Alkuperäinen fonttikoko
            justify="center",           # Keskittää rivitetyt rivit nätisti
            wraplength=450              # Rivitys raja pikseleinä (muuta peli-ikkunan koon mukaan)
        )
        self.lbl_morse.pack(pady=(15,5))
        #self.lbl_morse.pack(side="left", padx=10)

        # Kaiutinpainike (🔊 Unicode-merkki)
        self.btn_listen = ttk.Button(
            game_frame,
            text="🔊 morseta",
            width=12,
            command=self._listen_current_word
        )
        self.btn_listen.pack(pady=(0,15))
        

        # --- KORJATTU: Syötekenttä on nyt paljon lyhyempi (width=15) ---
        self.entry_var = tk.StringVar()
        self.entry_answer = ttk.Entry(
            game_frame, 
            textvariable=self.entry_var, 
            font=("Arial", 14), 
            justify="center",
            width=15
        )
        self.entry_answer.pack(pady=10)
        self.entry_answer.focus()
        self.entry_answer.bind("<Return>", lambda event: self._handle_submit())

        ttk.Button(game_frame, text="Tarkista (Enter)", command=self._handle_submit).pack(pady=5)

        # Edistynyt palaute-alue
        ttk.Label(game_frame, text="Edellinen palaute:", font=("Arial", 10, "italic")).pack(pady=(15, 2))
        
        self.txt_feedback = tk.Text(game_frame, height=5, font=("Courier", 14, "bold"), bg=self.root.cget("bg"), bd=0, highlightthickness=0)
        self.txt_feedback.pack(fill="x", pady=5)
        
        self.txt_feedback.tag_configure("correct", foreground="green")
        self.txt_feedback.tag_configure("wrong", foreground="red")
        self.txt_feedback.tag_configure("info", foreground="black", font=("Arial", 11, "normal"))
        self.txt_feedback.tag_configure("center", justify="center")

    def _create_stats_frame(self):
        stats_frame = ttk.Frame(self.root, padding="10")
        stats_frame.grid(row=0, column=1, sticky="nsew")

        ttk.Label(stats_frame, text="Oppimistilastot", font=("Arial", 12, "bold")).pack(pady=5)

        columns = ("char", "correct", "wrong", "pct")
        self.tree = ttk.Treeview(stats_frame, columns=columns, show="headings")
        
        self.tree.heading("char", text="Kirjain")
        self.tree.heading("correct", text="Oikein")
        self.tree.heading("wrong", text="Väärin")
        self.tree.heading("pct", text="Osaaminen")

        self.tree.column("char", width=75, anchor="center")
        self.tree.column("correct", width=75, anchor="center")
        self.tree.column("wrong", width=75, anchor="center")
        self.tree.column("pct", width=100, anchor="center")
        self.tree.pack(fill="both", expand=True, pady=(0, 10)) # Lisätty vähän väliä alle

        # UUSI PAINIKE TILLASTOJEN ALLE:
        self.btn_reset = ttk.Button(
            stats_frame, 
            text="🔄 Nollaa tilastot", 
            command=self._handle_reset
        )
        self.btn_reset.pack(fill="x")

    def _next_round(self):
        """Arpoo uuden sanan ja päivittää käyttöliittymän fontteineen."""
        self.model.get_new_advanced_word()
        
        # --- DYNAAMINEN FONTINKOKO PITKILLE SANOILLE ---
        current_word_len = len(self.model.current_word)
        if current_word_len >= 10:
            # Erittäin pitkät sanat (10+ merkkiä) -> pieni fontti
            self.lbl_morse.config(font=("Arial", 18, "bold"))
        elif current_word_len >= 8:
            # Keskipitkät sanat -> keskikokoinen fontti
            self.lbl_morse.config(font=("Arial", 22, "bold"))
        else:
            # Lyhyet sanat -> normaali iso ja selkeä fontti
            self.lbl_morse.config(font=("Arial", 28, "bold"))
        # -----------------------------------------------

        # Asetetaan uusi morsekoodi näkyviin
        self.lbl_morse.config(text=self.model.get_word_in_morse())
        self.entry_var.set("")
        
        allowed_str = " ".join(self.model.get_allowed_letters())
        self.lbl_allowed.config(text=f"Sallitut kirjaimet:\n{allowed_str}")
        
        if not self.starting_up:
            self.root.after(800, self._listen_current_word)

    def _handle_submit(self):
        user_answer = self.entry_var.get().strip().upper()
        if not user_answer:
            return

        target_word = self.model.current_word
        is_full_correct, level_up = self.model.check_answer_detailed(user_answer)

        # --- LISÄTÄÄN ÄÄNET TÄHÄN ---
        if is_full_correct:
            if level_up:
                play_levelup_sound()  # UUSI ÄÄNI TÄHÄN!
            else:
                play_correct_sound()
        else:
            # Tarkistetaan, saiko pelaaja yhtään kirjainta oikealle paikalleen
            # (Verrataan käyttäjän syötettä ja oikeaa sanaa)
            matched_any = any(
                i < len(target_word) and user_answer[i] == target_word[i] 
                for i in range(len(user_answer))
            )
            if matched_any:
                play_partial_sound()
            else:
                play_wrong_sound()
        # ----------------------------

        self.txt_feedback.config(state="normal")
        self.txt_feedback.delete("1.0", tk.END)
        
        max_len = max(len(user_answer), len(target_word))
        
        # --- KORJATTU: Kasvatettu kirjainten ja morse-merkkien välistä etäisyyttä ---
        # Käytetään 5 merkin levyistä saraketta per kirjain, jotta morsekoodit (esim. -... tai .---) mahtuvat ja erottuvat.
        
        # 1. RIVI: Arvaus
        self.txt_feedback.insert(tk.END, "Arvaus:  ")
        for i in range(max_len):
            t_char = target_word[i] if i < len(target_word) else " "
            g_char = user_answer[i] if i < len(user_answer) else " "
            tag = "correct" if t_char == g_char else "wrong"
            self.txt_feedback.insert(tk.END, f"{g_char:<5}", tag)

        # 2. RIVI: Oikea sana
        self.txt_feedback.insert(tk.END, "\nOikein:  ")
        for i in range(max_len):
            t_char = target_word[i] if i < len(target_word) else " "
            g_char = user_answer[i] if i < len(user_answer) else " "
            self.txt_feedback.insert(tk.END, f"{t_char:<5}", "correct")

        # 3. RIVI: Morse-koodit laajennetulla välillä
        self.txt_feedback.insert(tk.END, "\nMorse:   ")
        for i in range(max_len):
            t_char = target_word[i] if i < len(target_word) else " "
            g_char = user_answer[i] if i < len(user_answer) else " "
            m_code = MORSE_DICT.get(t_char, "") if t_char != " " else ""
            
            # Tasataan morsekoodi viemään 5 merkkiä tilaa, jolloin merkkien väliin jää selkeä rako
            self.txt_feedback.insert(tk.END, f"{m_code:<5}", "correct")

        if level_up:
            new_letter = self.model.get_allowed_letters()[-1]
            self.txt_feedback.insert(tk.END, f"\n\n🎉 TASO NOUSI! Uusi kirjain: {new_letter} ({MORSE_DICT[new_letter]})", "info")
        elif is_full_correct:
            self.txt_feedback.insert(tk.END, "\n\n✨ Täydellistä! Koko sana oikein.", "correct")

        self.txt_feedback.tag_add("center", "1.0", "end")
        self.txt_feedback.config(state="disabled")

        self._update_stats_view()
        self._next_round()

    def _handle_reset(self):
        """Kutsutaan, kun käyttäjä painaa 'Nollaa tilastot' -painiketta."""
        # Kysytään varmistus (opinnallinen, mutta estää vahingot)
        visual_confirm = tk.messagebox.askyesno(
            "Varmistus", 
            "Haluatko varmasti nollata kaikki oppimistilastot ja aloittaa alusta?"
        ) if hasattr(tk, 'messagebox') else True
        
        if visual_confirm:
            self.model.reset_game()       # Nollaa datan ja tallentaa tiedoston
            self._update_stats_view()     # Tyhjentää Treeview-taulukon graafisesti
            self._next_round()            # Arpoo uuden sanan alkutason kirjaimista
            
            # Tyhjennetään myös edellinen palautelaatikko
            self.txt_feedback.config(state="normal")
            self.txt_feedback.delete("1.0", tk.END)
            self.txt_feedback.config(state="disabled")

    def _update_stats_view(self):
        for row in self.tree.get_children():
            self.tree.delete(row)

        active_stats = {k: v for k, v in self.model.stats.items() if (v["correct"] + v["wrong"]) > 0}
        sorted_stats = sorted(
            active_stats.items(),
            key=lambda x: (x[1]["correct"] / (x[1]["correct"] + x[1]["wrong"] + 1e-9)),
        )

        for char, data in sorted_stats:
            total = data["correct"] + data["wrong"]
            pct_str = f"{(data['correct'] / total) * 100:.1f}%" if total > 0 else "0.0%"
            self.tree.insert("", "end", values=(char, data["correct"], data["wrong"], pct_str))


if __name__ == "__main__":
    root = tk.Tk()
    model = MorseGameModel("sanat.txt")
    app = MorseGraphQLViewAdvanced(root, model)
    root.mainloop()