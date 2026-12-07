import { NgModule } from '@angular/core';
import { RouterModule, Routes } from '@angular/router';
import { SharedModule } from '../shared/shared.module';
import { TrafficComponent } from './traffic.component';

const routes: Routes = [{ path: '', component: TrafficComponent }];

@NgModule({
  declarations: [TrafficComponent],
  imports: [SharedModule, RouterModule.forChild(routes)]
})
export class TrafficModule {}
