from kokoro import KPipeline
import soundfile as sf

pipeline = KPipeline(lang_code='en-us')
generator = pipeline("Hello, this is a test", voice='af_heart')

for i, (gs, ps, audio) in enumerate(generator):
    sf.write(f'test_output.wav', audio, 24000)
    print("Audio saved to test_output.wav")
    break