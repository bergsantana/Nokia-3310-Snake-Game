export type Cell = [number, number];

export type Scene = "MENU" | "PLAY" | "GAME_OVER";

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
  lcd_bg: [number, number, number];
  lcd_fg: [number, number, number];
  grid_line: [number, number, number];
  tick_start_hz: number;
  tick_max_hz: number;
  events: {
    ate_food: string;
    snake_died: string;
    game_over: string;
  };
}

export interface InitMessage {
  type: "init";
  config: ServerConfig;
}

export interface StateMessage {
  type: "state";
  scene: Scene;
  snake: Cell[];
  food: Cell | null;
  score: number;
  hi_score: number;
  events: string[];
  game_over: boolean;
  tick_hz: number;
}

export type ServerMessage = InitMessage | StateMessage;

export type ClientMessage =
  | { type: "command"; turn: "up" | "down" | "left" | "right" }
  | { type: "command"; action: "start" };

export function rgb(c: [number, number, number]): string {
  return `rgb(${c[0]}, ${c[1]}, ${c[2]})`;
}
