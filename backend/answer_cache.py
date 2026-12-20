from cachetools import TTLCache

CACHE_THRESHOLD = 3

question_counts = TTLCache(maxsize=1000, ttl=86400)
answer_cache = TTLCache(maxsize=100, ttl=86400)

#normalize the question by converting it to lowercase and removing extra whitespace
def normalize_question(question):
    return " ".join(question.lower().split())

#get the cached answer for a question if it exists
def get_cached_answer(question):
    key = normalize_question(question)
    return answer_cache.get(key)

#record the question and return True if it has been asked enough times to cache the answer
def record_question(question):
    key = normalize_question(question)
    question_counts[key] = question_counts.get(key, 0) + 1
    return question_counts[key] >= CACHE_THRESHOLD

#save the answer to the cache for a question
def save_cached_answer(question, response):
    key = normalize_question(question)
    answer_cache[key] = response

#view the contents of the cache
def view_cache():
    print("\n--- QUESTION COUNTS ---")
    for question, count in question_counts.items():
        print(f"{question}: {count}")

    print("\n--- CACHED ANSWERS ---")
    for question, answer in answer_cache.items():
        print(f"\nQuestion: {question}")
        print(f"Answer: {answer}")
