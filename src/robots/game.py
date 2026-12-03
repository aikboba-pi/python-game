from pathlib import Path
import pygame
from pygame import Surface

type TCoordinate = tuple[int, int]
type TRoute = tuple[TCoordinate, ...]


TILE_SIZE = 64
STATUS_HEIGHT = 104
FPS = 60

LEVEL = [
    "############",
    "#....#.....#",
    "#....#.....#",
    "#..........#",
    "#....#.....#",
    "#....#.....#",
    "############",
]

START_POSITION: TCoordinate = (1, 1)
DOOR_POSITION: TCoordinate = (10, 1)

COIN_POSITIONS: set[TCoordinate] = {
    (3, 1),
    (2, 5),
    (4, 3),
    (7, 1),
    (9, 5),
    (10, 3),
}

MONSTER_ROUTES: tuple[TRoute, ...] = (
    ((2, 3), (3, 3), (4, 3), (5, 3), (6, 3), (7, 3)),
    ((9, 1), (9, 2), (9, 3), (9, 4), (9, 5)),
)

DIRECTIONS: dict[int, TCoordinate] = {
    pygame.K_LEFT: (-1, 0),
    pygame.K_RIGHT: (1, 0),
    pygame.K_UP: (0, -1),
    pygame.K_DOWN: (0, 1),
    pygame.K_SPACE: (0, 0),
}


class Monster:
    """A monster that moves along a fixed route."""

    def __init__(self, route: TRoute):
        self.route = route
        self.index = 0
        self.direction = 1

    @property
    def position(self):
        return self.route[self.index]

    def move(self):
        if len(self.route) < 2:
            return

        next_index = self.index + self.direction

        if next_index < 0 or next_index >= len(self.route):
            self.direction *= -1
            next_index = self.index + self.direction

        self.index = next_index


class Game:
    def __init__(self):
        pygame.init()

        self.rows = len(LEVEL)
        self.columns = len(LEVEL[0])

        self.screen_width = self.columns * TILE_SIZE
        self.screen_height = STATUS_HEIGHT + self.rows * TILE_SIZE

        self.screen = pygame.display.set_mode(
            (self.screen_width, self.screen_height)
        )
        pygame.display.set_caption("Robot's Coin Escape")

        self.clock = pygame.time.Clock()

        self.font = pygame.font.Font(None, 32)
        self.small_font = pygame.font.Font(None, 24)
        self.message_font = pygame.font.Font(None, 48)

        self.images = self.load_images()
        self.new_game()

    def load_images(self) -> dict[str, Surface]:
        """Find and load the supplied images once."""

        base_directory = Path(__file__).resolve().parent
        images: dict[str, Surface] = {}

        for name in ("robot", "coin", "door", "monster"):
            filename = f"{name}.png"

            possible_paths = (
                base_directory / "images" / filename,
            )

            image_path = next(
                (path for path in possible_paths if path.is_file()),
                None,
            )

            if image_path is None:
                raise FileNotFoundError(
                    f"Cannot find {filename}. Put it beside game.py "
                    "or inside an images subfolder."
                )

            image = pygame.image.load(str(image_path)).convert_alpha()

            # Fit inside a tile without stretching the image.
            maximum_size = TILE_SIZE - 12
            scale = min(
                maximum_size / image.get_width(),
                maximum_size / image.get_height(),
            )

            new_size = (
                max(1, round(image.get_width() * scale)),
                max(1, round(image.get_height() * scale)),
            )

            images[name] = pygame.transform.smoothscale(image, new_size)

        return images

    def new_game(self):
        """Reset every part of the changing game state."""

        self.robot = START_POSITION
        self.coins = COIN_POSITIONS.copy()
        self.total_coins = len(self.coins)

        self.monsters = [
            Monster(route) for route in MONSTER_ROUTES
        ]

        self.turns = 0
        self.state = "playing"

    def main_loop(self):
        try:
            running = True

            while running:
                running = self.handle_events()

                if not running:
                    break

                self.draw()
                pygame.display.flip()
                self.clock.tick(FPS)
        finally:
            pygame.quit()

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False

            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return False

                if event.key == pygame.K_r:
                    self.new_game()

                elif event.key in DIRECTIONS:
                    self.take_turn(DIRECTIONS[event.key])

        return True

    def can_move_to(self, position: TCoordinate):
        """Check boundaries, walls, and the locked door."""

        x, y = position

        if not (0 <= x < self.columns and 0 <= y < self.rows):
            return False

        if LEVEL[y][x] == "#":
            return False

        if position == DOOR_POSITION and self.coins:
            return False

        return True

    def monster_at(self, position: TCoordinate):
        return any(
            monster.position == position
            for monster in self.monsters
        )

    def take_turn(self, direction: TCoordinate):
        """Process one complete player turn."""

        if self.state != "playing":
            return

        x, y = self.robot
        dx, dy = direction
        destination = (x + dx, y + dy)

        if not self.can_move_to(destination):
            return

        self.robot = destination
        self.turns += 1

        if self.monster_at(self.robot):
            self.state = "lost"
            return

        self.coins.discard(self.robot)

        if self.robot == DOOR_POSITION and not self.coins:
            self.state = "won"
            return

        self.move_monsters()

        if self.monster_at(self.robot):
            self.state = "lost"

    def move_monsters(self):
        for monster in self.monsters:
            monster.move()

    def tile_rect(self, position: TCoordinate):
        """Convert a grid position to its screen rectangle."""

        x, y = position

        return pygame.Rect(
            x * TILE_SIZE,
            STATUS_HEIGHT + y * TILE_SIZE,
            TILE_SIZE,
            TILE_SIZE,
        )

    def draw_sprite(self, name: str, position: TCoordinate):
        image = self.images[name]
        image_rect = image.get_rect(
            center=self.tile_rect(position).center
        )
        self.screen.blit(image, image_rect)

    def draw(self):
        self.screen.fill((25, 30, 40))

        self.draw_level()
        self.draw_door()

        for position in self.coins:
            self.draw_sprite("coin", position)

        for monster in self.monsters:
            self.draw_sprite("monster", monster.position)

        self.draw_sprite("robot", self.robot)
        self.draw_status_bar()

        if self.state != "playing":
            self.draw_end_message()

    def draw_level(self):
        for y, row in enumerate(LEVEL):
            for x, tile in enumerate(row):
                rectangle = self.tile_rect((x, y))

                if tile == "#":
                    pygame.draw.rect(
                        self.screen,
                        (65, 80, 105),
                        rectangle.inflate(-4, -4),
                        border_radius=6,
                    )
                else:
                    if (x + y) % 2 == 0:
                        color = (200, 210, 218)
                    else:
                        color = (188, 200, 210)

                    pygame.draw.rect(
                        self.screen,
                        color,
                        rectangle,
                    )

    def draw_door(self):
        rectangle = self.tile_rect(DOOR_POSITION)

        if self.coins:
            color = (200, 65, 65)
        else:
            color = (45, 180, 100)

        pygame.draw.rect(
            self.screen,
            color,
            rectangle.inflate(-6, -6),
            width=4,
            border_radius=6,
        )

        self.draw_sprite("door", DOOR_POSITION)

    def draw_status_bar(self):
        pygame.draw.rect(
            self.screen,
            (30, 40, 58),
            (0, 0, self.screen_width, STATUS_HEIGHT),
        )

        title = self.font.render(
            "Robot's Coin Escape",
            True,
            (255, 255, 255),
        )
        self.screen.blit(title, (16, 10))

        collected = self.total_coins - len(self.coins)
        counter = self.small_font.render(
            f"Coins: {collected}/{self.total_coins}   "
            f"Turns: {self.turns}",
            True,
            (255, 220, 110),
        )

        self.screen.blit(
            counter,
            (self.screen_width - counter.get_width() - 16, 16),
        )

        controls = self.small_font.render(
            "Arrows: move    Space: wait    R: restart    Esc: quit",
            True,
            (215, 225, 235),
        )
        self.screen.blit(controls, (16, 46))

        if self.coins:
            message = "Collect every coin to unlock the red door."
            color = (255, 185, 150)
        else:
            message = "Exit unlocked! Reach the green door."
            color = (120, 240, 160)

        objective = self.small_font.render(message, True, color)
        self.screen.blit(objective, (16, 75))

    def draw_end_message(self):
        board_height = self.rows * TILE_SIZE

        overlay = pygame.Surface(
            (self.screen_width, board_height),
            pygame.SRCALPHA,
        )
        overlay.fill((0, 0, 0, 190))
        self.screen.blit(overlay, (0, STATUS_HEIGHT))

        if self.state == "won":
            message = "You escaped!"
            color = (120, 255, 170)
        else:
            message = "A monster caught you!"
            color = (255, 145, 145)

        center_x = self.screen_width // 2
        center_y = STATUS_HEIGHT + board_height // 2

        heading = self.message_font.render(message, True, color)
        self.screen.blit(
            heading,
            heading.get_rect(center=(center_x, center_y - 30)),
        )

        instructions = self.small_font.render(
            "Press R to play again or Esc to quit.",
            True,
            (255, 255, 255),
        )
        self.screen.blit(
            instructions,
            instructions.get_rect(
                center=(center_x, center_y + 25)
            ),
        )


def main() -> None:
    Game().main_loop()


if __name__ == "__main__":
    main()