"""Route verification utility.

Verifies that all expected API routes are registered correctly.
Run as a script to check route configuration.
"""

import logging
from backend.app import create_app

# Set up logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = create_app()

# Collect all /api/v1 routes
routes = sorted(
    [r for r in app.url_map.iter_rules() if r.rule.startswith('/api/v1')],
    key=lambda x: x.rule
)

logger.info("Registered /api/v1 routes:")
logger.info("-" * 60)
for r in routes:
    methods = ', '.join(sorted(r.methods - {'HEAD', 'OPTIONS'}))
    logger.info(f"{r.rule:45s} {methods}")

logger.info("\nMissing endpoints check:")
expected = {
    '/api/v1/auth/register': ['POST'],
    '/api/v1/auth/login': ['POST'],
    '/api/v1/auth/me': ['GET'],
    '/api/v1/goals': ['POST', 'GET'],
    '/api/v1/goals/<int:goal_id>': ['PATCH', 'DELETE'],
    '/api/v1/checkin': ['POST'],
    '/api/v1/checkin/today': ['GET'],
    '/api/v1/checkin/history': ['GET'],
    '/api/v1/coach/chat/stream': ['POST'],
    '/api/v1/coach/daily': ['GET'],
    '/api/v1/coach/weekly': ['GET'],
    '/api/v1/insights': ['GET'],
    '/api/v1/insights/<int:insight_id>/read': ['POST'],
}

actual = {}
for r in app.url_map.iter_rules():
    if r.rule.startswith('/api/v1'):
        methods = sorted(r.methods - {'HEAD', 'OPTIONS'})
        actual[r.rule] = methods

all_ok = True
for route, expected_methods in expected.items():
    if route in actual:
        if actual[route] == expected_methods:
            logger.info(f"  [OK] {route} -> {','.join(expected_methods)}")
        else:
            logger.error(f"  [MISMATCH] {route} expected {expected_methods}, got {actual[route]}")
            all_ok = False
    else:
        logger.error(f"  [MISSING] {route} -> {expected_methods}")
        all_ok = False

if all_ok:
    logger.info("All routes verified successfully!")
else:
    logger.error("Route verification failed!")
