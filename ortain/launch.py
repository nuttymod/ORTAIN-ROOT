"""Standalone source-game launcher with a loading screen and a local SDK API."""
import argparse
import importlib.util
import os
from pathlib import Path
import sys
import threading
from .server import create_server

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("game_root")
    parser.add_argument("--entry",default="the_cube_beta_summer.py")
    args = parser.parse_args()
    root = Path(args.game_root).resolve(strict=True)
    entry = (root/args.entry).resolve(strict=True)
    if not entry.is_relative_to(root) or entry.suffix != ".py": parser.error("Entry must be a Python source file inside the game")
    server, token = create_server(root)
    threading.Thread(target=server.serve_forever,daemon=True).start()
    url = f"http://127.0.0.1:{server.server_port}/#"+token
    print("ORTAIN ROOT editor:",url,flush=True)
    sys.path.insert(0,str(root))
    os.chdir(root)
    try:
        import pygame
        pygame.init()
        surface = pygame.display.set_mode((960,540))
        pygame.display.set_caption("ORTAIN ROOT / The Cube Beta")
        surface.fill((9,12,18))
        for text,y,size,color in [("ORTAIN ROOT",160,72,(164,255,83)),("THE CUBE BETA / DEVELOPMENT MODE",250,26,(230,235,243)),("The terminal shows the local SDK address",310,24,(150,162,180))]:
            surface.blit(pygame.font.Font(None,size).render(text,True,color),(60,y))
        pygame.display.flip()
        pygame.event.pump()
        spec = importlib.util.spec_from_file_location("ortain_cube_game",entry)
        game = importlib.util.module_from_spec(spec)
        sys.modules[spec.name] = game
        spec.loader.exec_module(game)
        game.main()
    finally:
        server.shutdown()
        server.server_close()
if __name__ == "__main__": main()
