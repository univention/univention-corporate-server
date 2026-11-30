The S4 Connector join script now creates missing well-known groups in OpenLDAP
when group synchronization from Samba/AD to OpenLDAP is disabled.
It also repairs missing or incorrect Samba SIDs on existing well-known groups
that it can match unambiguously.
