import { Component, Input, OnChanges } from '@angular/core';
import { DataService } from '../core/data.service';
import { GraphEdge, GraphNode, TaskGraph } from '../core/models';
import { GraphPoint, canvasSize, edgeCurve, nodeCenter, nodeLeft, nodeTop } from '../shared/graph-layout';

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
export class TaskChainComponent implements OnChanges {
  @Input() taskId = '';

  graph: TaskGraph = { nodes: [], edges: [] };
  renderEdges: RenderEdge[] = [];
  width = 0;
  height = 0;

  constructor(private data: DataService) {}

  ngOnChanges(): void {
    this.data.taskGraph(this.taskId).subscribe(graph => {
      this.graph = graph;
      const size = canvasSize(graph.nodes);
      this.width = size.width;
      this.height = size.height;
      this.renderEdges = graph.edges.map(edge => ({ edge, path: this.pathFor(edge) }));
    });
  }

  left(n: GraphNode): number {
    return nodeLeft(n.col);
  }

  top(n: GraphNode): number {
    return nodeTop(n.row);
  }

  icon(kind: GraphNode['kind']): string {
    return { start: 'play', goal: 'target', intent: 'zap', fact: 'file-text', finding: 'bug', hint: 'info' }[kind];
  }

  private pathFor(edge: GraphEdge): string {
    const from = this.graph.nodes.find(n => n.id === edge.from);
    const to = this.graph.nodes.find(n => n.id === edge.to);
    if (!from || !to) return '';
    const a: GraphPoint = nodeCenter(from.col, from.row);
    const b: GraphPoint = nodeCenter(to.col, to.row);
    return edgeCurve(a, b);
  }
}
