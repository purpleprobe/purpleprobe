import { AfterViewInit, Component, ElementRef, Input, NgZone, OnChanges, OnDestroy, QueryList, ViewChildren } from '@angular/core';
import { DataService } from '../core/data.service';
import { GraphEdge, GraphNode, TaskGraph } from '../core/models';
import { GRAPH_NODE_H, GraphPoint, canvasSize, edgeCurve, nodeCenter, nodeLeft, nodeTop, stackedLayout } from '../shared/graph-layout';

interface RenderEdge {
  edge: GraphEdge;
  path: string;
}

/** The "explore chain" graph: how a task's goal breaks down into intents, which produce facts and findings.
 *  Nodes sit on a fixed (col, row) grid (see graph-layout.ts) rather than a real force layout - plenty for a
 *  few dozen nodes, and it never jitters between renders. */
@Component({
  selector: 'pp-task-chain',
  standalone: false,
  templateUrl: './task-chain.component.html',
  styleUrl: './task-chain.component.scss'
})
export class TaskChainComponent implements OnChanges, AfterViewInit, OnDestroy {
  @Input() taskId = '';
  @ViewChildren('nodeEl') nodeEls!: QueryList<ElementRef<HTMLElement>>;

  graph: TaskGraph = { nodes: [], edges: [] };
  renderEdges: RenderEdge[] = [];
  width = 0;
  height = 0;

  /** Positions once real card heights are known (see fitCanvasToNodes) - left(n)/top(n) prefer these
   *  over the static grid the moment they're available, so overlapping rows self-correct post-render. */
  private positions = new Map<string, GraphPoint>();
  private centers = new Map<string, GraphPoint>();
  private resizeObserver?: ResizeObserver;

  constructor(private data: DataService, private zone: NgZone) {}

  ngOnChanges(): void {
    this.data.taskGraph(this.taskId).subscribe(graph => {
      this.graph = graph;
      this.positions = new Map();
      this.centers = new Map();
      const size = canvasSize(graph.nodes);
      this.width = size.width;
      this.height = size.height;
      this.renderEdges = graph.edges.map(edge => ({ edge, path: this.pathFor(edge) }));
    });
  }

  ngAfterViewInit(): void {
    // Nodes render as soon as the view (re)builds its node list - re-measure every time that list
    // changes (new task graph, nodes added/removed), not just once on first load.
    this.nodeEls.changes.subscribe(() => this.observeNodes());
    this.observeNodes();
  }

  ngOnDestroy(): void {
    this.resizeObserver?.disconnect();
  }

  left(n: GraphNode): number {
    return this.positions.get(n.id)?.x ?? nodeLeft(n.col);
  }

  top(n: GraphNode): number {
    return this.positions.get(n.id)?.y ?? nodeTop(n.row);
  }

  icon(kind: GraphNode['kind']): string {
    return { start: 'play', goal: 'target', intent: 'zap', fact: 'file-text', finding: 'bug', hint: 'info' }[kind];
  }

  private pathFor(edge: GraphEdge): string {
    const from = this.graph.nodes.find(n => n.id === edge.from);
    const to = this.graph.nodes.find(n => n.id === edge.to);
    if (!from || !to) return '';
    const a: GraphPoint = this.centers.get(from.id) ?? nodeCenter(from.col, from.row);
    const b: GraphPoint = this.centers.get(to.id) ?? nodeCenter(to.col, to.row);
    return edgeCurve(a, b);
  }

  /** Nodes auto-size to their content (wrapped labels/detail text), so a card can render taller than
   *  the fixed GRAPH_ROW_H grid pitch assumes, overlapping whatever sits below it in the same column.
   *  Re-measure every node's real DOM height and re-stack the column using stackedLayout() so nothing
   *  overlaps and the canvas grows to fit the tallest column. */
  private observeNodes(): void {
    this.resizeObserver?.disconnect();
    if (typeof ResizeObserver === 'undefined' || !this.nodeEls?.length) return;
    this.resizeObserver = new ResizeObserver(() => this.zone.run(() => this.fitCanvasToNodes()));
    this.nodeEls.forEach(ref => this.resizeObserver!.observe(ref.nativeElement));
    this.fitCanvasToNodes();
  }

  private fitCanvasToNodes(): void {
    const heights = new Map<string, number>();
    this.nodeEls.forEach((ref, i) => {
      const node = this.graph.nodes[i];
      if (node) heights.set(node.id, ref.nativeElement.offsetHeight || GRAPH_NODE_H);
    });
    const layout = stackedLayout(this.graph.nodes, heights);
    this.positions = layout.positions;
    this.centers = layout.centers;
    this.width = Math.max(this.width, layout.width);
    this.height = layout.height;
    this.renderEdges = this.graph.edges.map(edge => ({ edge, path: this.pathFor(edge) }));
  }
}
