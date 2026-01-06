import os
import sys
import time
import threading
import pygame
import yt_dlp
import syncedlyrics
import imageio_ffmpeg

class SongPlayer:
    def __init__(self):
        self.stop_event = threading.Event()
        self.pause_event = threading.Event()
        self.lyric_offset = 0 # Delay lyrics by default (negative value delays lyrics appearance)
        # Initialize pygame mixer
        pygame.mixer.init(frequency=44100)

    def input_controls(self):
        """Thread to handle user input for controls."""
        print("Controls: p=pause, r=resume, s/q=stop, [ / ] nudge lyrics, o=offset")
        while not self.stop_event.is_set():
            try:
                cmd = input().strip().lower()
            except EOFError:
                break
            
            if cmd == "p":
                if not self.pause_event.is_set():
                    pygame.mixer.music.pause()
                    self.pause_event.set()
                    print("Paused")
            elif cmd == "r":
                if self.pause_event.is_set():
                    pygame.mixer.music.unpause()
                    self.pause_event.clear()
                    print("Resumed")
            elif cmd == "[":
                self.lyric_offset -= 0.5
                print(f"Lyric offset: {self.lyric_offset:+.2f}s (earlier)")
            elif cmd == "]":
                self.lyric_offset += 0.5
                print(f"Lyric offset: {self.lyric_offset:+.2f}s (later)")
            elif cmd == "o":
                print(f"Lyric offset: {self.lyric_offset:+.2f}s")
            elif cmd in ("s", "q"):
                self.stop()
                print("Stopped")
                break

    def download_song(self, song_name):
        """Downloads song from YouTube and converts to MP3."""
        print(f"Searching and downloading: {song_name}...")
        
        # Clean filename mostly for display/consistency
        safe_name = "".join([c for c in song_name if c.isalnum() or c in (' ', '-', '_')]).strip()
        output_template = os.path.join(os.getcwd(), f"{safe_name}.%(ext)s")
        mp3_filename = os.path.join(os.getcwd(), f"{safe_name}.mp3")

        # It's better to force a fresh download or handle existing files carefully
        # For now, let's just overwrite or use existing if user prefers (but we'll overwrite to match request "search... and download")
        
        ffmpeg_exe = imageio_ffmpeg.get_ffmpeg_exe()
        
        ydl_opts = {
            'format': 'bestaudio/best',
            'outtmpl': output_template,
            'default_search': 'ytsearch1',
            'autoprint': False,
            'quiet': True,
            'postprocessors': [{
                'key': 'FFmpegExtractAudio',
                'preferredcodec': 'mp3',
                'preferredquality': '192',
            }],
            'ffmpeg_location': ffmpeg_exe,
            'postprocessor_args': ["-ar", "44100"], # Ensure 44.1kHz for pygame compatibility
        }

        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(song_name, download=True)
            # info is a dict; if search, it's inside 'entries'
            if 'entries' in info:
                info = info['entries'][0]
            
            # The actual filename might differ if yt-dlp sanitizes it differently
            # We can rely on the fact that we set outtmpl, but yt-dlp might replace spaces etc.
            # A safer way is to prepare the filename ourselves or check what's generated.
            # However, for 'ytsearch1', outtmpl determines the base.
            pass

        # Since we used specific output template, we expect the file there.
        # But wait, yt-dlp might keep original title if we used %(title)s. 
        # We used f"{safe_name}.%(ext)s", so it should be fine.
        
        if os.path.exists(mp3_filename):
            print(f"Downloaded to: {mp3_filename}")
            return mp3_filename
        else:
            # Fallback check - sometimes extension handling is tricky
            # We will just listdir for the safe_name
            for f in os.listdir(os.getcwd()):
                if f.startswith(safe_name) and f.endswith(".mp3"):
                     return os.path.join(os.getcwd(), f)
            
            raise FileNotFoundError("Could not find downloaded MP3 file.")

    def fetch_lyrics(self, song_name):
        """Fetches synced lyrics (LRC) using syncedlyrics."""
        print(f"Fetching lyrics for: {song_name}...")
        lrc_content = syncedlyrics.search(song_name)
        if lrc_content:
            return self.parse_lrc(lrc_content)
        else:
            print("No synced lyrics found.")
            return []

    def parse_lrc(self, lrc_string):
        """Parses LRC string into (time_sec, text) tuples."""
        lyrics = []
        for line in lrc_string.splitlines():
            # Standard format: [mm:ss.xx] text
            if line.startswith('[') and ']' in line:
                try:
                    time_tag, text = line.split(']', 1)
                    time_tag = time_tag[1:] # remove [
                    
                    # mm:ss.xx or mm:ss
                    min_sec = time_tag.split(':')
                    if len(min_sec) == 2:
                        minutes = float(min_sec[0])
                        seconds = float(min_sec[1])
                        total_seconds = minutes * 60 + seconds
                        text = text.strip()
                        if text: # Skip empty lines if desired, or keep for spacing
                            lyrics.append((total_seconds, text))
                except ValueError:
                    continue
        return sorted(lyrics, key=lambda x: x[0])

    def play_with_lyrics(self, mp3_path, lyrics):
        """Plays the audio and prints lyrics with a typewriter effect."""
        print(f"Playing {mp3_path}...")
        pygame.mixer.music.load(mp3_path)
        pygame.mixer.music.play()
        
        idx = 0
        total_lines = len(lyrics)
        line_started = False
        typed_idx = 0
        char_delay = 0.05 # Default speed (faster than wishes_code for better flow)

        print("\n--- Controls: Ctrl+C to stop ---\n")

        try:
            while pygame.mixer.music.get_busy() and not self.stop_event.is_set():
                if self.pause_event.is_set():
                    time.sleep(0.02)
                    continue

                # get_pos returns ms. 
                pos_ms = pygame.mixer.music.get_pos()
                if pos_ms < 0:
                    time.sleep(0.02)
                    continue
                    
                current_time = pos_ms / 1000.0
                
                if idx < total_lines:
                    cue_time, text = lyrics[idx]
                    
                    # Logic from wishes_code.py adapted
                    if not line_started:
                        if current_time + self.lyric_offset >= cue_time:
                            line_started = True
                            typed_idx = 0
                            
                            # Estimate char_delay
                            if idx + 1 < total_lines:
                                next_time = lyrics[idx+1][0]
                                duration = next_time - cue_time
                                # Use a more conservative delay calculation
                                # If the user says it's "faster", maybe we want to type slower?
                                # Or maybe they mean the text appears too EARLY.
                                # The offset handles the "too early".
                                # For typing speed, let's aim to fill about 80% of the duration
                                available_time = max(1.0, duration * 0.8)
                                char_delay = available_time / max(1, len(text))
                                # Clamping: make it not faster than 0.05s per char (20 chars/sec)
                                # and not slower than 0.2s
                                char_delay = max(0.05, min(char_delay, 0.2))
                            else:
                                char_delay = 0.12

                        else:
                            time.sleep(0.01)
                            continue
                    
                    # Line is started, calculate how many chars to show
                    elapsed = (current_time + self.lyric_offset) - cue_time
                    target = int(elapsed / char_delay) + 1
                    target = max(0, min(target, len(text)))
                    
                    while typed_idx < target and not self.stop_event.is_set():
                        sys.stdout.write(text[typed_idx])
                        sys.stdout.flush()
                        typed_idx += 1
                    
                    # If line complete
                    if typed_idx >= len(text):
                        sys.stdout.write("\n")
                        sys.stdout.flush()
                        idx += 1
                        line_started = False
                else:
                    time.sleep(0.1)

        except KeyboardInterrupt:
            pass
        finally:
            self.stop()

    def stop(self):
        pygame.mixer.music.stop()
        self.stop_event.set()

    def run(self):
        song_name = input("Enter song name: ").strip()
        if not song_name:
            return

        try:
            mp3_path = self.download_song(song_name)
            lyrics = self.fetch_lyrics(song_name)
            
            if not lyrics:
                print("Playing without synced lyrics...")
            
            # Start control thread
            ctrl_thread = threading.Thread(target=self.input_controls, daemon=True)
            ctrl_thread.start()

            self.play_with_lyrics(mp3_path, lyrics)
            
        except Exception as e:
            print(f"Error: {e}")
        finally:
            self.stop()

if __name__ == "__main__":
    player = SongPlayer()
    player.run()
