import { Component, OnInit } from '@angular/core';
import { DataService } from '../core/data.service';
import { Agent } from '../core/models';
import { SeoService } from '../core/seo.service';

@Component({
  selector: 'pp-agents-page',
  standalone: false,
  templateUrl: './agents.component.html',
  styleUrl: './agents.component.scss'
})
export class AgentsComponent implements OnInit {
  agents: Agent[] = [];

  constructor(private data: DataService, private seo: SeoService) {}

  ngOnInit(): void {
    this.seo.setTitle('Operatives');
    this.data.agents().subscribe(rows => (this.agents = rows));
  }
}
