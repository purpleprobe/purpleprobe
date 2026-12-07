import { NgModule } from '@angular/core';
import { RouterModule, Routes } from '@angular/router';
import { SharedModule } from '../shared/shared.module';
import { FindingsComponent } from './findings.component';

const routes: Routes = [{ path: '', component: FindingsComponent }];

@NgModule({
  declarations: [FindingsComponent],
  imports: [SharedModule, RouterModule.forChild(routes)]
})
export class FindingsModule {}
