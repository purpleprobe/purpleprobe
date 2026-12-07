import { Component, Input, OnChanges } from '@angular/core';
import { DataService } from '../core/data.service';
import { AssetGraph, AssetGraphEdge, AssetGraphNode } from '../core/models';
import { GraphPoint, canvasSize, edgeCurve, nodeCenter, nodeLeft, nodeTop } from '../shared/graph-layout';

interface RenderEdge {
  edge: AssetGraphEdge;
  path: string;
}

const KIND_ICON: Record<AssetGraphNode['kind'], string> = {
  company: 'building',
  root_domain: 'globe',
  ip: 'server',
  subdomain: 'globe',
  service: 'plug',
  endpoint: 'link'
};

/** Which assets in scope have actually been tested, drawn as a small tree from the company down to endpoints. */
@Component({
  selector: 'pp-task-coverage',
  standalone: false,
  templateUrl: './task-coverage.component.html',
  styleUrl: './task-coverage.component.scss'
})
export class TaskCoverageComponent implements OnChanges {
  @Input() taskId = '';

  graph: AssetGraph = { nodes: [], edges: [] };
  renderEdges: RenderEdge[] = [];
  width = 0;
  height = 0;

  constructor(private data: DataService) {}

  ngOnChanges(): void {
    this.data.assetCoverage(this.taskId).subscribe(graph => {
      this.graph = graph;
      const size = canvasSize(graph.nodes);
      this.width = size.width;
      this.height = size.height;
      this.renderEdges = graph.edges.map(edge => ({ edge, path: this.pathFor(edge) }));
    });
  }

  get testedCount(): number {
    return this.graph.nodes.filter(n => n.status === 'tested').length;
  }

  left(n: AssetGraphNode): number {
    return nodeLeft(n.col);
  }

  top(n: AssetGraphNode): number {
    return nodeTop(n.row);
  }

  icon(kind: AssetGraphNode['kind']): string {
    return KIND_ICON[kind];
  }

  private pathFor(edge: AssetGraphEdge): string {
    const from = this.graph.nodes.find(n => n.id === edge.from);
    const to = this.graph.nodes.find(n => n.id === edge.to);
    if (!from || !to) return '';
    const a: GraphPoint = nodeCenter(from.col, from.row);
    const b: GraphPoint = nodeCenter(to.col, to.row);
    return edgeCurve(a, b);
  }
}
