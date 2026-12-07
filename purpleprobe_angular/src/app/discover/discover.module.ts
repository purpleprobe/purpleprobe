import { NgModule } from '@angular/core';
import { RouterModule, Routes } from '@angular/router';
import { SharedModule } from '../shared/shared.module';
import { DiscoverComponent } from './discover.component';

const routes: Routes = [{ path: '', component: DiscoverComponent }];

@NgModule({
  declarations: [DiscoverComponent],
  imports: [SharedModule, RouterModule.forChild(routes)]
})
export class DiscoverModule {}
