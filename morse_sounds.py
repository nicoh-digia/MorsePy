import numpy as np
import sounddevice as sd
import threading

# Nuotit
P0A=27.5
P0As=29.14
P0H=30.87
P1C=32.71
P1Cs=34.65
P1D=36.71
P1Ds=38.9
P1E=41.21
P1F=43.66
P1Fs=46.25
P1G=49
P1Gs=51.92
P1A=55
P1As=58.27
P1H=61.74
P2C=65.41
P2Cs=69.3
P2D=73.42
P2Ds=77.79
P2E=82.41
P2F=87.31
P2Fs=92.5
P2G=98
P2Gs=103.83
P2A=110
P2As=116.54
P2H=123.47
P3C=130.82
P3Cs=138.59
P3D=146.83
P3Ds=155.57
P3E=164.82
P3F=174.62
P3Fs=185
P3G=196
P3Gs=207.65
P3A=220
P3As=233.08
P3H=246.94
P4C=261.63
P4Cs=277.18
P4D=293.66
P4Ds=311.13
P4E=329.63
P4F=349.23
P4Fs=369.99
P4G=392
P4Gs=415.3
P4A=440
P4As=466.16
P4H=493.88
P5C=523.26
P5Cs=554.36
P5D=587.32
P5Ds=622.26
P5E=659.26
P5F=698.46
P5Fs=739.99
P5G=784
P5Gs=830.6
P5A=880
P5As=932.32
P5H=987.76
P6C=1046.52
P6Cs=1108.72
P6D=1174.64
P6Ds=1244.52
P6E=1318.52
P6F=1396.92
P6Fs=1479.98
P6G=1568
P6Gs=1661.2
P6A=1760
P6As=1864.64
P6H=1975.52
P7C=2093.04
P7Cs=2217.44
P7D=2349.28
P7Ds=2489.04
P7E=2637.04
P7F=2793.84
P7Fs=2959.96
P7G=3136
P7Gs=3322.4
P7A=3520
P7As=3729.28
P7H=3951.04
P8C=4186.08
P8Cs=4434.88
P8D=4698.56
P8Ds=4978.08
P8E=5274.08
P8F=5587.68
P8Fs=5919.92
P8G=6272
P8Gs=6644.8


def generate_tone_wave(frequency, duration, sr=44100, volume=0.15):
    """Luo puhtaan siniaallon numpy-taulukkona pehmeillä fadeilla."""
    t = np.linspace(0, duration, int(sr * duration), False)
    wave = np.sin(frequency * t * 2 * np.pi)
    
    # Pehmennetään alun ja lopun sähköiset napsahdukset (30ms fade)
    fade_len = min(int(sr * 0.03), len(wave) // 3)
    envelope = np.ones_like(wave)
    if fade_len > 0:
        envelope[:fade_len] = np.linspace(0, 1, fade_len)
        envelope[-fade_len:] = np.linspace(1, 0, fade_len)
        
    return wave * envelope * volume

def apply_tail_fade(buffer, sr=44100, fade_duration=0.05):
    """Pakottaa koko puskurin lopun liukumaan nollaan."""
    fade_len = int(sr * fade_duration)
    if len(buffer) > fade_len:
        fade_profile = np.linspace(1.0, 0.0, fade_len)
        buffer[-fade_len:] *= fade_profile
    return buffer

def _run_continuous_startup():
    sr = 44100
    total_duration = 5.5
    full_buffer = np.zeros(int(sr * total_duration))
    
    sequence = [
        {"freq": P6C, "start": 0.3, "dur": 0.2, "vol": 0.08},
        {"freq": P6C, "start": 0.7, "dur": 0.2, "vol": 0.08},

        {"freq": P6C, "start": 1.2, "dur": 0.2, "vol": 0.08},
        {"freq": P6C, "start": 1.6, "dur": 0.2, "vol": 0.08},

        {"freq": P6C, "start": 2.1, "dur": 0.2, "vol": 0.08},
        {"freq": P6C, "start": 2.5, "dur": 0.2, "vol": 0.08},
        
        {"freq": P3D, "start": 0.0, "dur": 2.0, "vol": 0.08},
        {"freq": P5D, "start": 0.2, "dur": 0.4, "vol": 0.07},
        {"freq": P5Fs, "start": 0.2, "dur": 0.4, "vol": 0.05},
        {"freq": P5D, "start": 0.8, "dur": 0.4, "vol": 0.07},
        {"freq": P5A, "start": 0.8, "dur": 0.4, "vol": 0.05},
        {"freq": P3A, "start": 1.5, "dur": 3.5, "vol": 0.10},
        {"freq": P4A, "start": 1.6, "dur": 2.5, "vol": 0.08},
        {"freq": P5C, "start": 1.9, "dur": 2.2, "vol": 0.08},
        {"freq": P5D, "start": 2.2, "dur": 1.9, "vol": 0.08},
        {"freq": P5E, "start": 2.5, "dur": 1.6, "vol": 0.09},
        {"freq": P5G, "start": 2.8, "dur": 1.3, "vol": 0.07}
    ]
    
    for note in sequence:
        start_idx = int(note["start"] * sr)
        wave = generate_tone_wave(note["freq"], note["dur"], sr, note["vol"])
        end_idx = start_idx + len(wave)
        if end_idx <= len(full_buffer):
            full_buffer[start_idx:end_idx] += wave
            
    # Pitkä loppuhäivytys koko teokselle
    full_buffer = apply_tail_fade(full_buffer, sr, fade_duration=1.5)

    max_val = np.max(np.abs(full_buffer))
    if max_val > 0.25:
        full_buffer = (full_buffer / max_val) * 0.25

    sd.play(full_buffer, sr)

def _run_continuous_levelup():
    sr = 44100
    total_duration = 0.6
    full_buffer = np.zeros(int(sr * total_duration))
    
    notes = [329.63, 415.30, 493.88, P5E, 830.61, 987.77]
    delay = 0.05
    
    for i, freq in enumerate(notes):
        start_idx = int(i * delay * sr)
        dur = 0.25 if i == len(notes)-1 else 0.12
        vol = 0.15
        wave = generate_tone_wave(freq, dur, sr, vol)
        
        end_idx = start_idx + len(wave)
        if end_idx <= len(full_buffer):
            full_buffer[start_idx:end_idx] += wave
            
    full_buffer = apply_tail_fade(full_buffer, sr, fade_duration=0.06)
        
    max_val = np.max(np.abs(full_buffer))
    if max_val > 0.25:
        full_buffer = (full_buffer / max_val) * 0.25
        
    sd.play(full_buffer, sr)

def _run_continuous_correct():
    sr = 44100
    total_duration = 0.3
    full_buffer = np.zeros(int(sr * total_duration))
    
    w1 = generate_tone_wave(P5C, 0.08, sr, 0.15)
    w2 = generate_tone_wave(P5E, 0.15, sr, 0.15)
    
    full_buffer[0:len(w1)] += w1
    start_2 = int(sr * 0.07)
    full_buffer[start_2:start_2+len(w2)] += w2
    
    full_buffer = apply_tail_fade(full_buffer, sr, fade_duration=0.05)
    
    sd.play(full_buffer, sr)

# --- JULKISET RAJAPINNAT ---

def play_startup_sound():
    threading.Thread(target=_run_continuous_startup, daemon=True).start()

def play_levelup_sound():
    threading.Thread(target=_run_continuous_levelup, daemon=True).start()

def play_correct_sound():
    threading.Thread(target=_run_continuous_correct, daemon=True).start()

def play_partial_sound():
    sr = 44100
    audio = generate_tone_wave(P4A, 0.15, sr, volume=0.15)
    audio = apply_tail_fade(audio, sr, fade_duration=0.04)
    sd.play(audio, sr)

def play_wrong_sound():
    sr = 44100
    duration = 0.22
    t = np.linspace(0, duration, int(sr * duration), False)
    freqs = np.linspace(P3A, 160, len(t))
    wave = np.sin(freqs * t * 2 * np.pi)
    
    fade_len = int(sr * 0.05)
    envelope = np.ones_like(wave)
    envelope[:fade_len] = np.linspace(0, 1, fade_len)
    envelope[-fade_len:] = np.linspace(1, 0, fade_len)
    
    audio = wave * envelope * 0.15
    audio = apply_tail_fade(audio, sr, fade_duration=0.04)
    sd.play(audio, sr)
    
def _run_morse_word(morse_code):
    """Muuttaa morse-koodijonon (esim. '.- -.--') yhdeksi soljuvaksi äänivirraksi."""
    sr = 44100
    dot_duration = 0.12  # Yhden pisteen kesto sekunneissa (määrittää nopeuden)
    dash_duration = dot_duration * 3
    char_space = dot_duration * 3
    
    # Lasketaan puskurin tarvitsema kokonaiskesto etukäteen
    total_dur = 0
    for char in morse_code:
        if char == '.': total_dur += dot_duration + dot_duration
        elif char == '-': total_dur += dash_duration + dot_duration
        elif char == ' ': total_dur += char_space
        
    # Luodaan tyhjä puskuri + pieni turvamarginaali loppuun
    full_buffer = np.zeros(int(sr * (total_dur + 0.5)))
    
    current_time = 0.0
    frequency = 600.0  # Perinteinen, korvalle miellyttävä morse-taajuus (600Hz)
    volume = 0.15
    
    for char in morse_code:
        if char == '.':
            wave = generate_tone_wave(frequency, dot_duration, sr, volume)
            start_idx = int(current_time * sr)
            full_buffer[start_idx:start_idx+len(wave)] += wave
            current_time += dot_duration + dot_duration # Ääni + merkin välinen tauko
        elif char == '-':
            wave = generate_tone_wave(frequency, dash_duration, sr, volume)
            start_idx = int(current_time * sr)
            full_buffer[start_idx:start_idx+len(wave)] += wave
            current_time += dash_duration + dot_duration # Ääni + merkin välinen tauko
        elif char == ' ':
            # Kirjainten välinen tauko (huomioidaan jo jätetty merkin välinen tauko)
            current_time += (char_space - dot_duration)

    # Pehmeä loppuhäivytys koko puskurille
    full_buffer = apply_tail_fade(full_buffer, sr, fade_duration=0.05)
    
    # Soitetaan valmis morse-sana
    sd.play(full_buffer, sr)

def play_morse_word_sound(morse_code):
    """Käynnistää morse-sanan piippauksen taustasäikeessä."""
    threading.Thread(target=_run_morse_word, args=(morse_code,), daemon=True).start()