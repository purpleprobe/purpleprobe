import { Component, OnInit } from '@angular/core';
import { DataService } from '../core/data.service';
import { McpServer } from '../core/models';
import { SeoService } from '../core/seo.service';

@Component({
  selector: 'pp-mcp-page',
  standalone: false,
  templateUrl: './mcp.component.html'
})
export class McpComponent implements OnInit {
  servers: McpServer[] = [];

  constructor(private data: DataService, private seo: SeoService) {}

  ngOnInit(): void {
    this.seo.setTitle('Connectors');
    this.data.mcpServers().subscribe(rows => (this.servers = rows));
  }
}
