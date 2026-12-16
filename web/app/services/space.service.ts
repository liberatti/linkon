import { Injectable, Injector, signal } from '@angular/core';
import { Observable, tap } from 'rxjs';
import { APIService } from './api.service';
import { Space } from 'app/models/space';
import { Page } from 'app/models/shared';
import { LocalStorageService } from 'app/services/local-storage.service';

@Injectable({
  providedIn: 'root'
})
export class SpaceService extends APIService<Space, number | string> {
  readonly selectedSpace = signal<Space | null>(null);

  constructor(
    protected override injector: Injector,
    private localStorageService: LocalStorageService
  ) {
    super(injector, 'space');
    const cached = this.localStorageService.get('selected_space');
    if (cached) {
      this.selectedSpace.set(cached);
    }
  }

  loadSelectedSpaceFromStorage(): Space | null {
    const cached = this.localStorageService.get('selected_space');
    if (cached) {
      this.selectedSpace.set(cached);
    }
    return cached;
  }

  setSelectedSpace(space: Space): void {
    this.selectedSpace.set(space);
    this.localStorageService.set('selected_space', space);
  }

  clearSelectedSpace(): void {
    this.selectedSpace.set(null);
    this.localStorageService.remove('selected_space');
  }

  loadSpaces(): Observable<Page<Space>> {
    return this.get().pipe(
      tap((res) => {
        if (res?.data && res.data.length > 0) {
          const current = this.selectedSpace();
          const match = current ? res.data.find(s => s.id === current.id) : null;
          if (match) {
            this.setSelectedSpace(match);
          } else if (!current) {
            this.setSelectedSpace(res.data[0]);
          }
        }
      })
    );
  }

  initialize(): Observable<Page<Space>> {
    return this.httpClient.get<Page<Space>>(`${this.END_POINT}/activate`).pipe(
      tap((res) => {
        if (res?.data && res.data.length > 0 && !this.selectedSpace()) {
          this.setSelectedSpace(res.data[0]);
        }
      })
    );
  }
}
