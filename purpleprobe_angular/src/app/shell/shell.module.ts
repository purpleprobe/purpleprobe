import { NgModule } from '@angular/core';
import { RouterModule, Routes } from '@angular/router';
import { SharedModule } from '../shared/shared.module';
import { ShellComponent } from './shell.component';

const routes: Routes = [
  {
    path: '',
    component: ShellComponent,
    children: [
      { path: '', redirectTo: 'dashboard', pathMatch: 'full' },
      { path: 'dashboard', loadChildren: () => import('../dashboard/dashboard.module').then(m => m.DashboardModule) },
      { path: 'chat', loadChildren: () => import('../chat/chat.module').then(m => m.ChatModule) },
      { path: 'tasks', loadChildren: () => import('../tasks/tasks.module').then(m => m.TasksModule) },
      { path: 'discover', loadChildren: () => import('../discover/discover.module').then(m => m.DiscoverModule) },
      { path: 'traffic', loadChildren: () => import('../traffic/traffic.module').then(m => m.TrafficModule) },
      { path: 'findings', loadChildren: () => import('../findings/findings.module').then(m => m.FindingsModule) },
      { path: 'assets', loadChildren: () => import('../assets/assets.module').then(m => m.AssetsModule) },
      { path: 'workspace', loadChildren: () => import('../workspace/workspace.module').then(m => m.WorkspaceModule) },
      { path: 'system', loadChildren: () => import('../system/system.module').then(m => m.SystemModule) }
    ]
  }
];

@NgModule({
  declarations: [ShellComponent],
  imports: [SharedModule, RouterModule.forChild(routes)]
})
export class ShellModule {}
