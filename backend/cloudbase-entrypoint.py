"""Honor the platform PORT, use one worker, and never print secrets."""
import os
import sys


if __name__ == '__main__':
    from app.config import get_settings
    from app.core.cloud_runtime import validate_cloud_runtime
    try:
        validate_cloud_runtime(get_settings())
        port = int(os.environ.get('PORT', '8080'))
        if not 1 <= port <= 65535:
            raise ValueError('PORT must be between 1 and 65535')
    except Exception:
        print('Cloud startup rejected: verify remote databases, secret variables and PORT.', file=sys.stderr)
        sys.exit(1)
    os.execvp(sys.executable, [sys.executable, '-m', 'uvicorn', 'app.interview_app:app',
                             '--host', '0.0.0.0', '--port', str(port), '--workers', '1'])
