"""
Simple startup script with better error handling.

Use this to start the API with detailed error messages.

Usage:
    python run_dev.py              # Start on default port 8000
    python run_dev.py --port 8001  # Start on custom port
"""

import sys
import logging
import argparse

def main() -> int:
    """Start the API server in development mode."""

    logging.basicConfig(
        level=logging.DEBUG,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    logger = logging.getLogger(__name__)
    logger.info("Starting Codity AI API...")

    try:
        logger.info("Importing FastAPI...")
        import uvicorn

        logger.info("App import will be resolved by Uvicorn")

        parser = argparse.ArgumentParser(description="Run Codity AI API")
        parser.add_argument("--port", type=int, default=8000, help="Port to run on (default: 8000)")
        parser.add_argument("--host", default="0.0.0.0", help="Host to bind to (default: 0.0.0.0)")
        args = parser.parse_args()

        logger.info(f"Starting uvicorn server on {args.host}:{args.port}...")
        uvicorn.run(
            "app.main:app",
            host=args.host,
            port=args.port,
            reload=True,
            log_level="info",
        )
        return 0

    except Exception as e:
        logger.error(f"Failed to start API: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    sys.exit(main())
