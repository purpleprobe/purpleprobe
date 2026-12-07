/** Shared layout math for the two node-link diagrams (explore chain, asset coverage). Nodes carry a simple
 *  (col, row) grid position instead of real force-directed coordinates - good enough for a handful of nodes,
 *  and deterministic so a screenshot never shifts between renders. */

export const GRAPH_COL_W = 236;
export const GRAPH_ROW_H = 96;
export const GRAPH_NODE_W = 200;
export const GRAPH_NODE_H = 60;
export const GRAPH_PAD = 28;

export interface GraphPoint {
  x: number;
  y: number;
}

export function nodeLeft(col: number): number {
  return GRAPH_PAD + col * GRAPH_COL_W;
}

export function nodeTop(row: number): number {
  return GRAPH_PAD + row * GRAPH_ROW_H;
}

export function nodeCenter(col: number, row: number): GraphPoint {
  return { x: nodeLeft(col) + GRAPH_NODE_W / 2, y: nodeTop(row) + GRAPH_NODE_H / 2 };
}

export function canvasSize(nodes: { col: number; row: number }[]): { width: number; height: number } {
  const maxCol = Math.max(0, ...nodes.map(n => n.col));
  const maxRow = Math.max(0, ...nodes.map(n => n.row));
  return { width: nodeLeft(maxCol) + GRAPH_NODE_W + GRAPH_PAD, height: nodeTop(maxRow) + GRAPH_NODE_H + GRAPH_PAD };
}

/** A smooth horizontal "S" curve between two node centers, like most node-graph tools draw. */
export function edgeCurve(a: GraphPoint, b: GraphPoint): string {
  const midX = (a.x + b.x) / 2;
  return `M ${a.x} ${a.y} C ${midX} ${a.y}, ${midX} ${b.y}, ${b.x} ${b.y}`;
}
