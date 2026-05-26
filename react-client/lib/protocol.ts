export type Cell = [number, number];

export type Scene = "MENU" | "PLAY" | "GAME_OVER";

export type RGB = [number, number, number];

export interface ServerConfig {
  cols: number;
  rows: number;
  cell_size: number;
  hud_height: number;
  width: number;
  height: number;
  wall_wrap: boolean;
  segment_padding: number;
  food_padding: number;
  draw_grid: boolean;
  lcd_bg: RGB;
  lcd_fg: RGB;
  grid_line: RGB;
  tick_start_hz: number;
  tick_max_hz: number;
  /** Map of player id (as a string) to RGB tuple. */
  player_colors: Record<string, RGB>;
  events: {
    ate_food: string;
    snake_died: string;
    game_over: string;
  };
}

export interface InitMessage {
  type: "init";
  your_player_id: number;
  max_players: number;
  config: ServerConfig;
}

export interface StateMessage {
  type: "state";
  scene: Scene;
  /** Map of player id (as a string) -> snake body cells. */
  snakes: Record<string, Cell[]>;
  alive: Record<string, boolean>;
  scores: Record<string, number>;
  food: Cell | null;
  hi_score: number;
  events: string[];
  game_over: boolean;
  connected_players: number[];
  tick_hz: number;
}

export interface ErrorMessage {
  type: "error";
  reason: string;
}

export type ServerMessage = InitMessage | StateMessage | ErrorMessage;

export type ClientMessage =
  | { type: "command"; turn: "up" | "down" | "left" | "right" }
  | { type: "command"; action: "start" };

export function rgb(c: RGB): string {
  return `rgb(${c[0]}, ${c[1]}, ${c[2]})`;
}
