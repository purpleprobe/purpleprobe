/** Shared layout math for the two node-link diagrams (explore chain, asset coverage). Nodes carry a simple
 *  (col, row) grid position instead of real force-directed coordinates - good enough for a handful of nodes,
 *  and deterministic so a screenshot never shifts between renders. */

export const GRAPH_COL_W = 236;
export const GRAPH_ROW_H = 96;
export const GRAPH_ROW_GAP = 20; // vertical breathing room between stacked cards once real heights are known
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

export interface StackedNode {
  id: string;
  col: number;
  row: number;
}

export interface StackedLayout {
  positions: Map<string, GraphPoint>; // top-left corner per node id
  centers: Map<string, GraphPoint>;
  width: number;
  height: number;
}

/** Repositions nodes into vertically-stacked lanes per column using each node's *real* rendered height
 *  (falls back to GRAPH_NODE_H for anything not yet measured) instead of the fixed GRAPH_ROW_H grid
 *  pitch nodeTop() assumes - a tall card (long label/detail text) would otherwise visually overlap
 *  whatever sits in the row below it in the same column. Column (horizontal stage) is unchanged; row
 *  only decides stacking order within that column. */
export function stackedLayout<T extends StackedNode>(nodes: T[], heights: Map<string, number>): StackedLayout {
  const byCol = new Map<number, T[]>();
  for (const n of nodes) {
    const list = byCol.get(n.col) ?? [];
    list.push(n);
    byCol.set(n.col, list);
  }

  const positions = new Map<string, GraphPoint>();
  const centers = new Map<string, GraphPoint>();
  let maxBottom = 0;
  for (const colNodes of byCol.values()) {
    colNodes.sort((a, b) => a.row - b.row);
    let y = GRAPH_PAD;
    for (const n of colNodes) {
      const h = heights.get(n.id) ?? GRAPH_NODE_H;
      positions.set(n.id, { x: nodeLeft(n.col), y });
      centers.set(n.id, { x: nodeLeft(n.col) + GRAPH_NODE_W / 2, y: y + h / 2 });
      y += h + GRAPH_ROW_GAP;
      maxBottom = Math.max(maxBottom, y - GRAPH_ROW_GAP);
    }
  }

  const maxCol = Math.max(0, ...nodes.map(n => n.col));
  return {
    positions,
    centers,
    width: nodeLeft(maxCol) + GRAPH_NODE_W + GRAPH_PAD,
    height: maxBottom + GRAPH_PAD,
  };
}

/** A smooth horizontal "S" curve between two node centers, like most node-graph tools draw. */
export function edgeCurve(a: GraphPoint, b: GraphPoint): string {
  const midX = (a.x + b.x) / 2;
  return `M ${a.x} ${a.y} C ${midX} ${a.y}, ${midX} ${b.y}, ${b.x} ${b.y}`;
}
