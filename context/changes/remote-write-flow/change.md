---
change_id: remote-write-flow
title: Trace Prometheus remote write flow in vminsert and compare with vmagent twin
status: preparing
created: 2026-12-04
updated: 2026-12-04
archived_at: null
---

## Notes

Badam przepływ Prometheus remote write (POST /api/v1/write), od trasy w app/vminsert/main.go, przez handler app/vminsert/promremotewrite/request_handler.go i wspólny parser (lib/protoparser/promremotewrite/stream, protoparserutil/compress_reader.go), aż do zapisu, i porównuję go z bliźniaczym handlerem w app/vmagent/promremotewrite. Mapa repo wskazuje ingestion jako strefę ryzyka o największym zasięgu (lib/prompb ma 54 importerów), w której 16 handlerów protokołów jest ręcznie powielonych między vminsert i vmagent i prawie nigdy nie zmienia się razem. Chcę potwierdzić lub obalić cztery niewiadome: czy różnice między bliźniakami są celowe, czy ta ścieżka ma jakiekolwiek testy, jak kończy się uszkodzone lub niekompletne body (tło: nieskończona pętla w Firehose, #11424) i kto spoza repo zależy od tego endpointu.
