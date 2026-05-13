import speech_recognition as sr
import os
import tempfile

def transcribe_audio_to_text(audio_file_path=None):
    """
    Transcribes audio from a file or from the microphone.
    If audio_file_path is provided, it reads the file.
    Otherwise, it attempts to record using sounddevice (more compatible than pyaudio on 3.14).
    """
    recognizer = sr.Recognizer()
    
    try:
        if audio_file_path:
            # Handle streamlit UploadedFile or string path
            with sr.AudioFile(audio_file_path) as source:
                audio_data = recognizer.record(source)
        else:
            # Microphone recording using sounddevice fallback
            try:
                import sounddevice as sd
                import numpy as np
                from scipy.io import wavfile
                
                fs = 44100  # Sample rate
                seconds = 5  # Duration of recording
                
                print("Recording for 5 seconds...")
                # Use a small duration for testing, or adjust as needed
                recording = sd.rec(int(seconds * fs), samplerate=fs, channels=1, dtype='int16')
                sd.wait()  # Wait until recording is finished
                
                # Save to a temporary file
                with tempfile.NamedTemporaryFile(suffix='.wav', delete=False) as tmp_file:
                    tmp_filename = tmp_file.name
                
                wavfile.write(tmp_filename, fs, recording)
                
                # Now read it back into SpeechRecognition
                with sr.AudioFile(tmp_filename) as source:
                    audio_data = recognizer.record(source)
                
                # Cleanup
                os.remove(tmp_filename)
                
            except ImportError:
                return "Error: Could not find sounddevice. Please run 'pip install sounddevice scipy numpy' or use the 'Upload Audio' option."
            except Exception as e:
                return f"Error during recording: {e}. Please try the 'Upload Audio' option instead."
        
        # Using Google's free speech recognition
        text = recognizer.recognize_google(audio_data)
        return text
    
    except sr.WaitTimeoutError:
        return "Error: Listening timed out while waiting for phrase to start"
    except sr.UnknownValueError:
        return "Error: Speech Recognition could not understand audio"
    except sr.RequestError as e:
        return f"Error: Could not request results from Speech Recognition service; {e}"
    except Exception as e:
        return f"Error: An unexpected error occurred: {e}"

def extract_expense_from_text(text):
    """
    A simple rule-based approach to extract amount and description.
    """
    text = text.lower()
    amount = 0.0
    description = text
    
    words = text.split()
    for word in words:
        clean_word = word.replace('$', '').replace('₹', '').replace('€', '').replace('£', '')
        try:
            amount = float(clean_word)
            break
        except ValueError:
            continue
            
    return {
        "text": text,
        "amount": amount,
        "description": description
    }
