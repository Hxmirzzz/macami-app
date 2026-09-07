import time
import os
import threading
import json
from datetime import datetime
import requests
from io import BytesIO
import sys
import math
import random

# Importar dependencias opcionales
try:
    from colorama import Fore, Back, Style, init
    init(autoreset=True)
    COLORAMA_AVAILABLE = True
except ImportError:
    COLORAMA_AVAILABLE = False
    class MockColor:
        def __getattr__(self, name): return ""
    Fore = Back = Style = MockColor()

try:
    import pygame
    PYGAME_AVAILABLE = True
except ImportError:
    PYGAME_AVAILABLE = False

try:
    from mutagen.mp3 import MP3
    from mutagen.id3 import ID3NoHeaderError
    MUTAGEN_AVAILABLE = True
except ImportError:
    MUTAGEN_AVAILABLE = False

try:
    import librosa
    import numpy as np
    LIBROSA_AVAILABLE = True
except ImportError:
    LIBROSA_AVAILABLE = False

# Para entrada no bloqueante
if os.name == 'nt':
    import msvcrt
else:
    import select

class EnhancedLyricsPlayer:
    def __init__(self):
        self.is_playing = False
        self.is_paused = False
        self.current_time = 0
        self.song_data = {}
        self.audio_file = None
        self.start_time = None
        self.pause_time = 0
        self.visual_effects = True
        self.theme = "spotify"
        self.animation_frame = 0
        self.last_display = ""  # Para evitar parpadeo
        
        # Temas visuales
        self.themes = {
            "spotify": {
                "primary": Fore.GREEN,
                "secondary": Fore.WHITE,
                "accent": Fore.LIGHTGREEN_EX,
                "muted": Fore.LIGHTBLACK_EX,
                "bg": Back.BLACK
            },
            "dark": {
                "primary": Fore.CYAN,
                "secondary": Fore.WHITE,
                "accent": Fore.LIGHTCYAN_EX,
                "muted": Fore.LIGHTBLACK_EX,
                "bg": Back.BLACK
            },
            "neon": {
                "primary": Fore.MAGENTA,
                "secondary": Fore.CYAN,
                "accent": Fore.YELLOW,
                "muted": Fore.BLUE,
                "bg": Back.BLACK
            }
        }
        
        if PYGAME_AVAILABLE:
            pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)
    
    def get_colors(self):
        """Obtiene colores del tema actual"""
        if not COLORAMA_AVAILABLE:
            return {"primary": "", "secondary": "", "accent": "", "muted": "", "bg": ""}
        return self.themes.get(self.theme, self.themes["spotify"])
    
    def clear_screen_once(self):
        """Limpia la pantalla solo una vez al inicio"""
        os.system('cls' if os.name == 'nt' else 'clear')
    
    def check_input(self):
        """Verifica entrada sin bloquear"""
        if os.name == 'nt':
            if msvcrt.kbhit():
                return msvcrt.getch().decode('utf-8', errors='ignore').lower()
        else:
            if select.select([sys.stdin], [], [], 0)[0]:
                return sys.stdin.read(1).lower()
        return None
    
    # =================== FUNCIONES ORIGINALES DE AUDIO ===================
    
    def load_audio_file(self, file_path):
        """Carga archivo de audio local"""
        if not PYGAME_AVAILABLE:
            print("❌ pygame no disponible para reproducir audio")
            return False
            
        try:
            self.audio_file = file_path
            
            if MUTAGEN_AVAILABLE and file_path.endswith('.mp3'):
                audio = MP3(file_path)
                duration = audio.info.length
            else:
                sound = pygame.mixer.Sound(file_path)
                duration = sound.get_length()
            
            self.song_data['audio_duration'] = duration
            print(f"✅ Audio cargado: {os.path.basename(file_path)} ({self.format_time(duration)})")
            return True
            
        except Exception as e:
            print(f"❌ Error cargando audio: {e}")
            return False
    
    def load_lyrics_from_file(self, lyrics_file):
        """Carga letras desde archivo JSON o LRC"""
        try:
            if lyrics_file.endswith('.json'):
                with open(lyrics_file, 'r', encoding='utf-8') as f:
                    lyrics_data = json.load(f)
                    self.song_data.update(lyrics_data)
            
            elif lyrics_file.endswith('.lrc'):
                lyrics = self.parse_lrc_file(lyrics_file)
                self.song_data['lyrics'] = lyrics
                
            print(f"✅ Letras cargadas desde: {lyrics_file}")
            return True
            
        except Exception as e:
            print(f"❌ Error cargando letras: {e}")
            return False
    
    def parse_lrc_file(self, lrc_file):
        """Parsea archivo LRC"""
        lyrics = []
        with open(lrc_file, 'r', encoding='utf-8') as f:
            for line in f:
                line = line.strip()
                if line.startswith('[') and ']' in line:
                    time_part = line[1:line.index(']')]
                    text_part = line[line.index(']')+1:]
                    
                    if ':' in time_part:
                        try:
                            parts = time_part.split(':')
                            minutes = int(parts[0])
                            seconds = float(parts[1])
                            timestamp = minutes * 60 + seconds
                            lyrics.append((timestamp, text_part))
                        except ValueError:
                            continue
        
        return sorted(lyrics)
    
    def play_audio(self):
        """Reproduce audio"""
        if not PYGAME_AVAILABLE or not self.audio_file:
            return False
            
        try:
            pygame.mixer.music.load(self.audio_file)
            pygame.mixer.music.play()
            self.start_time = time.time()
            return True
        except Exception as e:
            print(f"❌ Error reproduciendo audio: {e}")
            return False
    
    def pause_audio(self):
        """Pausa la reproducción"""
        if PYGAME_AVAILABLE:
            pygame.mixer.music.pause()
            self.is_paused = True
            self.pause_time = self.get_real_time()
    
    def resume_audio(self):
        """Reanuda la reproducción"""
        if PYGAME_AVAILABLE:
            pygame.mixer.music.unpause()
            self.is_paused = False
            self.start_time = time.time() - self.pause_time
    
    def stop_audio(self):
        """Detiene la reproducción"""
        if PYGAME_AVAILABLE:
            pygame.mixer.music.stop()
        self.is_playing = False
        self.is_paused = False
        self.start_time = None
        self.pause_time = 0
    
    # =================== FUNCIONES DE VISUALIZACIÓN MEJORADA ===================
    
    def get_real_time(self):
        """Obtiene tiempo real de reproducción"""
        if self.is_paused:
            return self.pause_time
        elif self.start_time:
            return time.time() - self.start_time + self.pause_time
        else:
            return 0
    
    def format_time(self, seconds):
        """Formatea tiempo a MM:SS"""
        minutes = int(seconds // 60)
        seconds = int(seconds % 60)
        return f"{minutes:02d}:{seconds:02d}"
    
    def get_current_lyric(self):
        """Obtiene letra actual y siguiente"""
        current_time = self.get_real_time()
        current_lyric = ""
        next_lyric = ""
        
        for i, (timestamp, lyric) in enumerate(self.song_data.get('lyrics', [])):
            if timestamp <= current_time:
                current_lyric = lyric
                if i + 1 < len(self.song_data['lyrics']):
                    next_lyric = self.song_data['lyrics'][i + 1][1]
            else:
                break
        
        return current_lyric, next_lyric
    
    def create_smooth_progress_bar(self, progress, width=50):
        """Crea barra de progreso sin parpadeo"""
        colors = self.get_colors()
        filled_length = int(width * progress)
        
        # Efecto sutil sin parpadeo excesivo
        pulse_pos = filled_length - 1 if filled_length > 0 else 0
        
        bar = ""
        for i in range(width):
            if i < filled_length - 1:
                bar += colors["primary"] + "█"
            elif i == pulse_pos and self.animation_frame % 10 < 5:
                bar += colors["accent"] + "▓"
            elif i == pulse_pos:
                bar += colors["primary"] + "█"
            else:
                bar += colors["muted"] + "░"
        
        return bar + Style.RESET_ALL if COLORAMA_AVAILABLE else bar
    
    def create_mini_visualizer(self, width=20):
        """Crea mini visualizador sin parpadeo excesivo"""
        if not self.visual_effects or self.is_paused:
            return " " * width
        
        colors = self.get_colors()
        vis = ""
        
        for i in range(width):
            # Frecuencia más baja para menos parpadeo
            height = abs(math.sin(i * 0.5 + self.animation_frame * 0.1))
            if height > 0.7:
                vis += colors["accent"] + "▓"
            elif height > 0.4:
                vis += colors["primary"] + "▒"
            else:
                vis += colors["muted"] + "░"
        
        return vis + Style.RESET_ALL if COLORAMA_AVAILABLE else vis
    
    def build_interface_string(self):
        """Construye la interfaz completa como string para evitar parpadeo"""
        colors = self.get_colors()
        lines = []
        
        # Header
        title = self.song_data.get('title', 'Canción Desconocida')
        artist = self.song_data.get('artist', 'Artista Desconocido')
        
        lines.append(colors["accent"] + "█" * 70)
        lines.append(colors["primary"] + f"♪ ENHANCED LYRICS PLAYER ♪".center(70))
        lines.append(colors["accent"] + "█" * 70)
        lines.append("")
        lines.append(colors["primary"] + f"🎵 {title}")
        lines.append(colors["secondary"] + f"🎤 {artist}")
        lines.append("")
        
        # Progreso
        current_time = self.get_real_time()
        duration = self.song_data.get('audio_duration', 180)
        progress = min(current_time / duration, 1.0) if duration > 0 else 0
        
        progress_bar = self.create_smooth_progress_bar(progress)
        time_str = f"{self.format_time(current_time)} / {self.format_time(duration)}"
        
        lines.append(colors["secondary"] + "⏱️  " + progress_bar)
        lines.append(colors["muted"] + f"    {time_str}".center(60))
        lines.append("")
        
        # Estado
        if self.is_paused:
            status = colors["muted"] + "⏸️  PAUSADO"
        else:
            # Cambio de icono más sutil
            icons = ["▶️", "🔊"] if self.animation_frame % 20 < 10 else ["🎵", "🎶"]
            status = colors["primary"] + f"{icons[0]} REPRODUCIENDO"
        
        lines.append(status.center(70))
        lines.append("")
        
        # Mini visualizador
        if self.visual_effects:
            visualizer = self.create_mini_visualizer()
            lines.append(colors["secondary"] + "🎚️  " + visualizer)
            lines.append("")
        
        # Letras
        current_lyric, next_lyric = self.get_current_lyric()
        
        lines.append(colors["accent"] + "🎤 LETRAS SINCRONIZADAS".center(70))
        lines.append(colors["primary"] + "▄" * 70)
        lines.append("")
        
        if current_lyric:
            # Efecto más sutil en letras
            if self.visual_effects and self.animation_frame % 30 < 15:
                display = f"✨ {current_lyric}"
            else:
                display = f"🎯 {current_lyric}"
            lines.append(colors["primary"] + display.center(70))
        else:
            lines.append(colors["muted"] + "🎯 Esperando letra...".center(70))
        
        lines.append("")
        
        if next_lyric:
            lines.append(colors["secondary"] + f"📝 Próxima: {next_lyric}".center(70))
        
        lines.append("")
        lines.append(colors["primary"] + "▀" * 70)
        lines.append("")
        
        # Controles
        lines.append(colors["secondary"] + "⌨️  CONTROLES:")
        lines.append(colors["muted"] + "   ⏯️  [ESPACIO] Pausar/Reanudar")
        lines.append(colors["muted"] + "   🎨 [T] Cambiar Tema")
        lines.append(colors["muted"] + "   ✨ [V] Toggle Efectos")
        lines.append(colors["muted"] + "   ❌ [Q] Salir")
        lines.append("")
        lines.append(colors["accent"] + "─" * 70)
        
        info = f"Tema: {self.theme.upper()} | Efectos: {'ON' if self.visual_effects else 'OFF'}"
        lines.append(colors["muted"] + info.center(70))
        
        return "\n".join(lines) + (Style.RESET_ALL if COLORAMA_AVAILABLE else "")
    
    def update_display(self):
        """Actualiza display solo si cambió para evitar parpadeo"""
        new_display = self.build_interface_string()
        
        # Solo actualizar si el contenido cambió significativamente
        if new_display != self.last_display:
            # Mover cursor al inicio sin limpiar
            print("\033[H", end="")
            print(new_display)
            self.last_display = new_display
    
    def handle_controls(self):
        """Maneja controles de usuario"""
        key = self.check_input()
        if key:
            if key == ' ':  # Pausar/reanudar
                if self.is_paused:
                    self.resume_audio()
                else:
                    self.pause_audio()
            elif key == 't':  # Cambiar tema
                themes = list(self.themes.keys())
                current_idx = themes.index(self.theme)
                self.theme = themes[(current_idx + 1) % len(themes)]
            elif key == 'v':  # Toggle efectos
                self.visual_effects = not self.visual_effects
            elif key == 'q':  # Salir
                return False
        return True
    
    def play_with_enhanced_visuals(self):
        """Reproduce con visuales mejorados sin parpadeo"""
        if not self.audio_file:
            print("❌ No hay archivo de audio cargado")
            return
        
        print("🎵 Iniciando reproducción con visuales mejorados...")
        time.sleep(1)
        
        # Limpiar pantalla una sola vez
        self.clear_screen_once()
        print("\033[?25l", end="")  # Ocultar cursor
        
        if not self.play_audio():
            print("❌ Error iniciando reproducción")
            return
        
        self.is_playing = True
        
        try:
            while self.is_playing:
                # Actualizar display suavemente
                self.update_display()
                
                # Manejar controles
                if not self.handle_controls():
                    break
                
                # Verificar si terminó la canción
                if PYGAME_AVAILABLE and not pygame.mixer.music.get_busy() and not self.is_paused:
                    break
                
                # Incrementar frame más lento para menos parpadeo
                self.animation_frame += 1
                
                # FPS más bajo para estabilidad
                time.sleep(0.2)  # 5 FPS
                
        except KeyboardInterrupt:
            pass
        finally:
            print("\033[?25h", end="")  # Mostrar cursor
            self.stop_audio()
            print(f"\n{self.get_colors()['primary']}🎵 Reproducción terminada")

def main():
    print("🎵 Enhanced Lyrics Player - Estilo Spotify")
    print("=" * 50)
    print()
    
    # Verificar dependencias
    missing = []
    if not PYGAME_AVAILABLE:
        missing.append("pygame")
    if not MUTAGEN_AVAILABLE:
        missing.append("mutagen")
    if not COLORAMA_AVAILABLE:
        missing.append("colorama")
    
    if missing:
        print("💡 Para funcionalidad completa instala:")
        print(f"   pip install {' '.join(missing)}")
        print()
    
    print("Opciones:")
    print("1. 🎵 Cargar archivo MP3 y LRC")
    print("2. 🎮 Demo de ejemplo")
    print("3. 📖 Instrucciones")
    
    choice = input("\nElige opción: ")
    
    player = EnhancedLyricsPlayer()
    
    if choice == "1":
        # Cargar archivos reales
        audio_file = input("📁 Ruta del archivo MP3: ").strip().strip('"')
        lrc_file = input("📄 Ruta del archivo LRC: ").strip().strip('"')
        
        if player.load_audio_file(audio_file) and player.load_lyrics_from_file(lrc_file):
            # Obtener metadatos
            player.song_data['title'] = input("🎵 Título (opcional): ") or os.path.basename(audio_file)
            player.song_data['artist'] = input("🎤 Artista (opcional): ") or "Desconocido"
            
            print("\n🎵 ¡Todo listo! Iniciando reproducción...")
            time.sleep(2)
            player.play_with_enhanced_visuals()
        else:
            print("❌ Error cargando archivos")
    
    elif choice == "2":
        # Demo con datos de ejemplo
        player.song_data = {
            "title": "Demo Song",
            "artist": "Demo Artist",
            "audio_duration": 120,
            "lyrics": [
                (0, ""),
                (5, "Esta es una demostración"),
                (10, "Del reproductor mejorado"),
                (15, "Con efectos visuales suaves"),
                (20, "Y sin parpadeo molesto"),
                (25, "Puedes cambiar temas con T"),
                (30, "Y activar efectos con V"),
                (35, "La música fluye suavemente"),
                (40, "Mientras las letras se sincronizan")
            ]
        }
        
        # Simular audio para demo
        player.audio_file = "demo"
        player.start_time = time.time()
        player.is_playing = True
        
        print("🎮 Iniciando demo...")
        time.sleep(1)
        
        # Demo visual sin audio real
        player.clear_screen_once()
        print("\033[?25l", end="")
        
        try:
            for _ in range(600):  # 2 minutos de demo
                player.update_display()
                if not player.handle_controls():
                    break
                player.animation_frame += 1
                time.sleep(0.2)
        except KeyboardInterrupt:
            pass
        finally:
            print("\033[?25h", end="")
            print(f"\n{player.get_colors()['primary']}🎵 Demo terminado")
    
    elif choice == "3":
        print("\n📖 INSTRUCCIONES:")
        print("=" * 30)
        print("1. Prepara tu archivo MP3")
        print("2. Crea o descarga archivo LRC con letras sincronizadas")
        print("3. Ejecuta opción 1 y proporciona las rutas")
        print("4. Durante reproducción usa:")
        print("   • ESPACIO: Pausar/reanudar")
        print("   • T: Cambiar tema visual")
        print("   • V: Activar/desactivar efectos")
        print("   • Q: Salir")
        print("\nFormato LRC ejemplo:")
        print("[00:15.00]Primera línea")
        print("[00:20.50]Segunda línea")

if __name__ == "__main__":
    main()