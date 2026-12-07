import { NgModule } from '@angular/core';
import { RouterModule, Routes } from '@angular/router';
import { SharedModule } from '../shared/shared.module';
import { AssetSyncComponent } from './asset-sync.component';
import { AssetsComponent } from './assets.component';

const routes: Routes = [
  { path: '', component: AssetsComponent },
  { path: 'sync', component: AssetSyncComponent }
];

@NgModule({
  declarations: [AssetsComponent, AssetSyncComponent],
  imports: [SharedModule, RouterModule.forChild(routes)]
})
export class AssetsModule {}
