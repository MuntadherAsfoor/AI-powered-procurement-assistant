import time
from collections import defaultdict

USER_LIMIT = 10
GLOBAL_LIMIT = 30
TIME_WINDOW = 60

user_requests = defaultdict(list)
global_requests = []

#check if a user has exceeded the rate limit
def check_rate_limit(user_id):
    now = time.time()

    user_requests[user_id] = [
        t for t in user_requests[user_id]
        if now - t < TIME_WINDOW
    ]

    global_requests[:] = [
        t for t in global_requests
        if now - t < TIME_WINDOW
    ]

    if len(user_requests[user_id]) >= USER_LIMIT:
        return False

    if len(global_requests) >= GLOBAL_LIMIT:
        return False

    user_requests[user_id].append(now)
    global_requests.append(now)

    return True