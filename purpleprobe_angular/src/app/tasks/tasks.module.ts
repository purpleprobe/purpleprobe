import { NgModule } from '@angular/core';
import { RouterModule, Routes } from '@angular/router';
import { SharedModule } from '../shared/shared.module';
import { TaskChainComponent } from './task-chain.component';
import { TaskCoverageComponent } from './task-coverage.component';
import { TaskDetailComponent } from './task-detail.component';
import { TasksListComponent } from './tasks-list.component';

const routes: Routes = [
  { path: '', component: TasksListComponent },
  { path: ':id', component: TaskDetailComponent }
];

@NgModule({
  declarations: [TasksListComponent, TaskDetailComponent, TaskChainComponent, TaskCoverageComponent],
  imports: [SharedModule, RouterModule.forChild(routes)]
})
export class TasksModule {}
