"""DBusMenu wire model and optional transport, independent of a desktop."""
from __future__ import annotations
import asyncio
import queue
from types import SimpleNamespace
import pytest
from tyx.platform.global_menu import properties, shortcut, make_interface, BusTransport, LAYOUT_SIGNATURE


def test_protocol_property_values_and_shortcut_labels() -> None:
	"""Verify protocol property values and shortcut labels."""
	assert shortcut('Ctrl+Shift+S')==[['Control','Shift','S']]
	assert shortcut('')==[]
	assert properties({'type':'separator'})=={'type':('s','separator'),'visible':('b',True)}
	item=dict(type='checkbutton',label='With_under',underline=0,state='disabled',variable=SimpleNamespace(get=lambda:True))
	props=properties(item)
	assert props['label']==('s','_With__under')
	assert props['toggle-type']==('s','checkmark') and props['toggle-state']==('i',1)
	assert props['enabled']==('b',False)
	item.update(type='radiobutton',value=False)
	assert properties(item)['toggle-state']==('i',0)
	assert properties(dict(type='command',label='Save'))['icon-name']==('s','document-save')


def test_dbus_interface_signatures_layout_and_events() -> None:
	"""Verify D-Bus interface signatures layout and events."""
	pytest.importorskip('dbus_next')
	from dbus_next import Variant,DBusError
	transport=SimpleNamespace(snapshot=(7,{0:({},[1]),1:({'label':('s','File'),'children-display':('s','submenu')},[2]),2:({'label':('s','Save'),'enabled':('b',True)},[])}),events=queue.Queue())
	service=make_interface(transport)
	info=service.introspect()
	assert {s.name:s.signature for s in info.signals}=={'LayoutUpdated':'ui','ItemsPropertiesUpdated':'a(ia{sv})a(ias)','ItemActivationRequested':'iu'}
	layout=service.layout(0,-1,[])
	assert layout[2][0].signature==LAYOUT_SIGNATURE
	assert layout[2][0].value[2][0].value[1]['label'].value=='Save'
	assert service.layout(1,0,['label'])==[1,{'label':Variant('s','File')},[]]
	with pytest.raises(DBusError):service.require(999)
	service.replace((8,{0:({},[])})) # Signal marshalling must also be valid.
	assert service.revision==8


def test_bus_loop_shutdown_race_is_harmless() -> None:
	"""Verify bus loop shutdown race is harmless."""
	transport=BusTransport(1,(1,{0:({},[])}),queue.Queue())
	loop=asyncio.new_event_loop();transport.loop=loop;loop.close()
	transport.publish((2,{0:({},[])}));transport.stop()
	assert transport.closed.is_set()


def test_property_updates_keep_desktop_layout_and_action_identities() -> None:
	"""Verify property updates keep desktop layout and action identities."""
	pytest.importorskip('dbus_next')
	transport=SimpleNamespace(snapshot=(1,{0:({},[1]),1:({'label':('s','Check'),'toggle-state':('i',0),'shortcut':('aas',[['Control','K']])},[])}),events=queue.Queue())
	service=make_interface(transport);layouts=[];updates=[]
	service.LayoutUpdated=lambda *args:layouts.append(args)
	service.ItemsPropertiesUpdated=lambda *args:updates.append(args)
	service.replace((2,{0:({},[1]),1:({'label':('s','Check'),'toggle-state':('i',1)},[])}))
	assert layouts==[] and len(updates)==1
	assert updates[0][0][0][0]==1 and updates[0][0][0][1]['toggle-state'].value==1
	assert updates[0][1]==[[1,['shortcut']]]
	service.replace((3,{0:({},[1]),1:({'label':('s','Check'),'toggle-state':('i',1)},[])}))
	assert len(updates)==1 and layouts==[]
	service.replace((4,{0:({},[1,2]),1:({'label':('s','Check'),'toggle-state':('i',1)},[]),2:({'label':('s','New')},[])}))
	assert layouts==[(4,0)]
