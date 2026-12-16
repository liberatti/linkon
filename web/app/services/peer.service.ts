import { Injectable, Injector } from '@angular/core';
import { HttpParams } from '@angular/common/http';
import { Observable } from 'rxjs';
import { APIService } from './api.service';
import { Peer, PeerSessionsResponse } from 'app/models/peer';
import { Page } from 'app/models/shared';

@Injectable({
  providedIn: 'root'
})
export class PeerService extends APIService<Peer, string> {
  constructor(protected override injector: Injector) {
    super(injector, 'peer');
  }

  getBySpace(spaceId: number): Observable<Page<Peer>> {
    const params = new HttpParams().set('space_id', String(spaceId));
    return this.httpClient.get<Page<Peer>>(this.END_POINT, { params });
  }

  getNextIp(spaceId: number): Observable<{ local_ip: string }> {
    const params = new HttpParams().set('space_id', String(spaceId));
    return this.httpClient.get<{ local_ip: string }>(`${this.END_POINT}/next-ip`, { params });
  }

  downloadConfig(peerId: string): Observable<Blob> {
    return this.httpClient.get(`${this.END_POINT}/${peerId}/config`, {
      responseType: 'blob'
    });
  }

  getSessions(peerId: string): Observable<PeerSessionsResponse> {
    return this.httpClient.get<PeerSessionsResponse>(`${this.END_POINT}/${peerId}/sessions`);
  }

  regenerateKeys(peerId: string): Observable<Peer> {
    return this.httpClient.post<Peer>(`${this.END_POINT}/${peerId}/regenerate-keys`, {});
  }

  regeneratePresharedKey(peerId: string): Observable<Peer> {
    return this.httpClient.post<Peer>(`${this.END_POINT}/${peerId}/regenerate-preshared-key`, {});
  }
}
