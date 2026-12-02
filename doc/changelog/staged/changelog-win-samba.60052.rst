The lifecycle of Samba in both :program:`univention-samba` and :program:`univention-samba4` is now handled by the native systemd unit ``samba.service`` instead of legacy SysV init script :file:`/etc/init.d/samba`.
Samba should now be controlled using :command:`systemctl`, but the behavior is otherwise unchanged.
The init script remains as a wrapper that forwards to :command:`systemctl`.
