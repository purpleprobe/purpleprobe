import { NgModule } from '@angular/core';
import { RouterModule, Routes } from '@angular/router';
import { SharedModule } from '../shared/shared.module';
import { AgentsComponent } from './agents.component';
import { ApprovalsComponent } from './approvals.component';
import { InterceptComponent } from './intercept.component';
import { LlmComponent } from './llm.component';
import { LogsComponent } from './logs.component';
import { McpComponent } from './mcp.component';
import { SettingsComponent } from './settings.component';
import { SkillsComponent } from './skills.component';
import { ToolsComponent } from './tools.component';

const routes: Routes = [
  { path: '', redirectTo: 'llm', pathMatch: 'full' },
  { path: 'llm', component: LlmComponent },
  { path: 'agents', component: AgentsComponent },
  { path: 'mcp', component: McpComponent },
  { path: 'skills', component: SkillsComponent },
  { path: 'tools', component: ToolsComponent },
  { path: 'intercept', component: InterceptComponent },
  { path: 'approvals', component: ApprovalsComponent },
  { path: 'logs', component: LogsComponent },
  { path: 'settings', component: SettingsComponent }
];

@NgModule({
  declarations: [LlmComponent, AgentsComponent, McpComponent, SkillsComponent, ToolsComponent, InterceptComponent, ApprovalsComponent, LogsComponent, SettingsComponent],
  imports: [SharedModule, RouterModule.forChild(routes)]
})
export class SystemModule {}
