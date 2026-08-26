# SecureLink — Entry Point
import sys
import os

# Ensure src is on path when running as script OR frozen exe
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

def main():
    from src.ui.app import SecureLinkApp
    app = SecureLinkApp()
    app.mainloop()

if __name__ == "__main__":
    main()
