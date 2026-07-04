import yt_dlp
from pydub import AudioSegment 
import os 

DOWNLOAD_DIR = 'downloads'
os.makedirs(DOWNLOAD_DIR,exist_ok=True)

# point pydub to the ffmpeg executable so AudioSegment can read/convert files
FFMPEG_EXE = r"C:\Users\Minal\Downloads\ffmpeg\ffmpeg-8.1.2-essentials_build\bin\ffmpeg.exe"
AudioSegment.converter = FFMPEG_EXE


def download_youtube_audio(url :str) -> str:
    output_path = os.path.join(DOWNLOAD_DIR, "%(title)s.%(ext)s")
    # path to the ffmpeg executable (required by yt_dlp postprocessors and pydub)
    FFMPEG_EXE = r"C:\Users\Minal\Downloads\ffmpeg\ffmpeg-8.1.2-essentials_build\bin\ffmpeg.exe"

    ydl_opts = {
        "format" : "bestaudio/best",
        "outtmpl" : output_path,
        "ffmpeg_location": FFMPEG_EXE,
        "postprocessors" : [
            {
                "key" : "FFmpegExtractAudio",
                "preferredcodec" : "wav",
                "preferredquality" : "192",
            }
        ],
        "quiet" : True,#if want to see download processing make it false
    }

    with yt_dlp.YoutubeDL(ydl_opts) as ydl:
        info = ydl.extract_info(url,download=True)
        # prepare_filename returns the original container name; postprocessor should
        # create a .wav when ffmpeg is available. Build the expected .wav path
        # from the prepared filename's stem to be robust against different input ext.
        filename = os.path.splitext(ydl.prepare_filename(info))[0] + ".wav"
    return filename

#data = download_youtube_audio("https://youtu.be/xlYJhtL0qbQ?si=dv__KPz_NWFYR2tV")

# above code download youtuve audio but not mp 4 and it automaticaly comes in wav format , but there is problem sometimes there is dual audio come when we use ear phone both ear buds release dual audio 
#  we want mono audio and 16khz which is required audio 
#and then download in wav format

#normal video converting into wav
def convert_to_wav(input_path: str) -> str:
    """
    Convert any audio/video file to WAV format using PyDub.
    """
    output_path = os.path.splitext(input_path)[0] + "_converted.wav"#upcoming result it divide and with first part it add _converted.wav

    audio = AudioSegment.from_file(input_path) #audio segm decide which type of file mp3 mmp4
    audio = audio.set_channels(1).set_frame_rate(16000)#chanel[1] set to mono audio and 16khz now if big file is there it will get set to 16
    audio.export(output_path, format="wav")#save

    return output_path

#data_final = convert_to_wav(data)


# chunks works in miliseconds

def chunk_audio(wav_path : str, chunk_minutes : int = 10) -> list:
    audio = AudioSegment.from_wav(wav_path)
    chunk_ms = chunk_minutes * 60 * 1000 #converted into milisec

    chunks = []

    for i,start in enumerate(range(0,len(audio),chunk_ms)):
        chunk = audio[start : start + chunk_ms]
        chunk_path = f"{wav_path}_chunk_{i}.wav"
        chunk.export(chunk_path, format = "wav")

        chunks.append(chunk_path)

    return chunks

#print(chunk_audio(data_final))

def process_input(source: str) -> list:
    """
    Process the user's input, whether it is a YouTube URL or a local audio file.
    Returns a list of audio chunks ready for transcription.
    """

    # Check if the input is a YouTube URL
    if source.startswith("http://") or source.startswith("https://"):
        print("Detected YouTube URL. Downloading audio...")
        wav_path = download_youtube_audio(source)

    # Otherwise, assume it is a local audio/video file
    else:
        print("Detected local file. Converting to WAV...")
        wav_path = convert_to_wav(source)

    # Split the WAV file into smaller chunks
    print("Chunking audio...")
    chunks = chunk_audio(wav_path)

    print(f"Audio ready. {len(chunks)} chunks created.")

    return chunks