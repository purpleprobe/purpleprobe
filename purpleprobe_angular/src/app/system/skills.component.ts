import { Component, OnInit } from '@angular/core';
import { DataService } from '../core/data.service';
import { Skill } from '../core/models';
import { SeoService } from '../core/seo.service';

@Component({
  selector: 'pp-skills-page',
  standalone: false,
  templateUrl: './skills.component.html',
  styleUrl: './skills.component.scss'
})
export class SkillsComponent implements OnInit {
  skills: Skill[] = [];

  constructor(private data: DataService, private seo: SeoService) {}

  ngOnInit(): void {
    this.seo.setTitle('Playbooks');
    this.data.skills().subscribe(rows => (this.skills = rows));
  }

  toggle(id: string): void {
    this.data.toggleSkill(id).subscribe(rows => (this.skills = rows));
  }
}
