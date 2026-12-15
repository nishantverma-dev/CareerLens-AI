import os

os.environ["GEMINI_API_KEY"] = ""  # tests run in demo mode unless a test opts in
os.environ["RATE_LIMIT_PER_MINUTE"] = "1000"
