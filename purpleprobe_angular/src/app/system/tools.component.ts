import { Component, OnInit } from '@angular/core';
import { DataService } from '../core/data.service';
import { Tool } from '../core/models';
import { SeoService } from '../core/seo.service';

@Component({
  selector: 'pp-tools-page',
  standalone: false,
  templateUrl: './tools.component.html'
})
export class ToolsComponent implements OnInit {
  tools: Tool[] = [];

  constructor(private data: DataService, private seo: SeoService) {}

  ngOnInit(): void {
    this.seo.setTitle('Arsenal');
    this.data.tools().subscribe(rows => (this.tools = rows));
  }
}
