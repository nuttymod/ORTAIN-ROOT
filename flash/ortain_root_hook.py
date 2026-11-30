"""CubeBeta/1 startup hook for the native ORTAIN ROOT overlay."""
import pygame


class MenuClock:
    def __init__(self, clock, controller):
        self.clock = clock
        self.controller = controller

    def tick(self, fps=0):
        limit = self.controller.config["menu_fps"]
        return self.clock.tick(min(fps, limit) if fps and limit else limit or fps)

    def __getattr__(self, name):
        return getattr(self.clock, name)


def cap_menu(app, name, controller):
    original = getattr(app, name, None)
    if not callable(original):
        return

    def menu(*args, **kwargs):
        clock = app.clock
        app.clock = MenuClock(clock, controller)
        try:
            return original(*args, **kwargs)
        finally:
            app.clock = clock

    setattr(app, name, menu)


def on_load(app, userdata):
    # CPELoader supplies game_root after validating the existing flash profile.
    controller = RootController(app, game_root)
    controller.export()
    previous_events = app.common_events
    previous_loading = app.fall_update_screen
    panel = RootPanel(controller)

    previous_run = getattr(app, "run", None)
    if callable(previous_run):
        def run(*args, **kwargs):
            try:
                return previous_run(*args, **kwargs)
            finally:
                controller.close()

        app.run = run

    for method in ("main_menu", "settings_menu", "addons_menu"):
        cap_menu(app, method, controller)

    addons = getattr(app, "addons", None)
    if addons is not None:
        reload_addons = addons.reload

        def reload_with_requests(*args, **kwargs):
            result = reload_addons(*args, **kwargs)
            controller.scan_addon_requests()
            return result

        addons.reload = reload_with_requests

    def events(incoming):
        if not controller.ready or controller.active:
            return previous_events(incoming)
        if any(event.type == pygame.QUIT for event in incoming):
            return previous_events(incoming)
        closed = False
        if controller.requests:
            request = controller.requests.popleft()
            controller.active = True
            try:
                closed = panel.permission(request)
            finally:
                controller.active = False
        for event in list(incoming):
            if event.type == pygame.KEYDOWN and event.key == pygame.K_F3:
                incoming.remove(event)
                if not closed:
                    controller.active = True
                    try:
                        closed = panel.open()
                    finally:
                        controller.active = False
        if closed:
            incoming[:] = [pygame.event.Event(pygame.QUIT)]
        return previous_events(incoming)

    def loading(*args, **kwargs):
        if not previous_loading(*args, **kwargs):
            return False
        end = pygame.time.get_ticks() + 1000
        while pygame.time.get_ticks() < end:
            if not app.common_events(pygame.event.get()):
                return False
            screen = app.screen
            width, height = screen.get_size()
            screen.fill((9, 12, 18))
            for font, text, y, color in (
                (app.large, "ORTAIN ROOT", height // 2 - 30, (164, 255, 83)),
                (app.small, "F3 opens the game file editor", height // 2 + 25, (215, 228, 239)),
            ):
                label = font.render(text, True, color)
                screen.blit(label, label.get_rect(center=(width // 2, y)))
            pygame.display.flip()
            app.clock.tick(60)
        controller.ready = True
        controller.scan_addon_requests()
        if controller.config_error:
            app.notify(controller.config_error, 8)
        return True

    app.common_events = events
    app.fall_update_screen = loading
