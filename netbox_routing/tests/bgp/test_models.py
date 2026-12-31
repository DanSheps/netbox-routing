from dcim.models import Interface
from utilities.testing import create_test_device

from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django.test import TestCase

from netbox_routing.models.bgp import *
from netbox_routing.tests.base import *
from netbox_routing.tests.bgp.base import *

__all__ = ('BGPRouterTestCase',)


class BGPRouterTestCase(ASNMixin, TestCase):
    model = BGPRouter

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()

    def test_model(self):
        name = 'BGP Router 1'
        instance = self.model(
            name=name,
            asn=self.asn,
        )
        instance.full_clean()
        instance.save()
        self.assertIsInstance(instance, self.model)
        self.assertEqual(str(instance), f'{name} ({self.asn})')
        self.assertEqual(instance.asn, self.asn)

    def test_unique_together(self):
        name = 'BGP Router 1'
        instance = self.model(
            name=name,
            asn=self.asn,
        )
        instance.full_clean()
        instance.save()

    def test_clone_does_not_raise_attribute_error(self):
        """
        Regression test: BGPRouter.clone() should not raise AttributeError
        when clone_fields contains fields with inaccessible reverse relations
        (GenericRelations with related_name='+'). The fix filters clone_fields
        to separate accessible from inaccessible fields, calls parent clone()
        with only accessible fields, then attempts to manually clone fields
        from the inaccessible set that do have accessible accessors.
        """
        name = 'BGP Router Clone Test'
        instance = self.model(
            name=name,
            asn=self.asn,
        )
        instance.full_clean()
        instance.save()

        # This should not raise AttributeError: 'BGPRouter' object has no attribute '+'
        attrs = instance.clone()

        # Verify that clone returns a dict with at least asn (a valid field)
        self.assertIsInstance(attrs, dict)
        self.assertEqual(attrs.get('asn'), self.asn.pk)

    def test_clone_with_assigned_device(self):
        """
        Test that clone() includes the assigned_object when device is populated.
        """
        from utilities.testing import create_test_device

        name = 'BGP Router with Device'
        device = create_test_device(name='test-bgp-device')

        instance = self.model.objects.create(
            name=name,
            asn=self.asn,
            assigned_object=device,
        )

        # Clone the instance
        attrs = instance.clone()

        # Verify that clone returns a dict
        self.assertIsInstance(attrs, dict)

        # Verify asn is included
        self.assertEqual(attrs.get('asn'), self.asn.pk)

        # Verify assigned_object is included
        self.assertIn('device', attrs)


class BGPScopeTestCase(BGPRouterMixin, VRFMixin, TestCase):
    model = BGPScope

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()

    def test_model(self):
        instance = self.model(
            router=self.router,
        )
        instance.full_clean()
        instance.save()
        self.assertIsInstance(instance, self.model)
        self.assertEqual(str(instance), f'{self.router}: Global VRF')
        self.assertEqual(instance.router, self.router)

    def test_model_with_vrf(self):
        instance = self.model(
            router=self.router,
            vrf=self.vrf,
        )
        instance.full_clean()
        instance.save()
        self.assertIsInstance(instance, self.model)
        self.assertEqual(str(instance), f'{self.router}: {self.vrf}')
        self.assertEqual(instance.router, self.router)
        self.assertEqual(instance.vrf, self.vrf)

    def test_unique_together(self):
        instance = self.model(
            router=self.router,
        )
        instance.full_clean()
        instance.save()

        instance = self.model(
            router=self.router,
            vrf=self.vrf,
        )
        instance.full_clean()
        instance.save()

        instance = self.model(
            router=self.router,
        )

        with self.assertRaises(ValidationError):
            instance.full_clean()
        with self.assertRaises(IntegrityError):
            instance.save()


class BGPAddressFamilyTestCase(BGPScopeMixin, TestCase):
    model = BGPAddressFamily

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()

    def test_model(self):
        instance = self.model(scope=self.scope, address_family='ipv4-unicast')
        instance.full_clean()
        instance.save()
        self.assertIsInstance(instance, self.model)
        self.assertEqual(instance.scope, self.scope)
        self.assertEqual(instance.address_family, 'ipv4-unicast')

    def test_model_invalid_af(self):
        instance = self.model(
            scope=self.scope,
            address_family='invalid',
        )
        with self.assertRaises(ValidationError):
            instance.full_clean()

    def test_unique_together(self):
        instance = self.model(
            scope=self.scope,
            address_family='ipv4-unicast',
        )
        instance.full_clean()
        instance.save()

        instance = self.model(
            scope=self.scope,
            address_family='ipv6-unicast',
        )
        instance.full_clean()
        instance.save()

        instance = self.model(
            scope=self.scope,
            address_family='ipv4-unicast',
        )

        with self.assertRaises(ValidationError):
            instance.full_clean()
        with self.assertRaises(IntegrityError):
            instance.save()


class BGPPeerTestCase(BGPScopeMixin, AddressesMixin, TestCase):
    model = BGPPeer

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()
        cls.interface = Interface.objects.create(
            device=create_test_device(name='Test BGP Device'),
            name='Ethernet1',
            type='virtual',
        )

    def test_model(self):
        instance = self.model(name='Test Peer', scope=self.scope, peer=self.peer_address)
        instance.full_clean()
        instance.save()
        self.assertIsInstance(instance, self.model)
        self.assertEqual(instance.scope, self.scope)
        self.assertEqual(instance.peer, self.peer_address)

    def test_unique_together(self):
        instance = self.model(name='Test Peer', scope=self.scope, peer=self.peer_address)
        instance.full_clean()
        instance.save()

        instance = self.model(name='Test Peer', scope=self.scope, peer=self.peer_address)

        with self.assertRaises(ValidationError):
            instance.full_clean()
        with self.assertRaises(IntegrityError):
            instance.save()

    def test_conflicting_peer_and_interface_is_invalid(self):
        instance = self.model(
            name='Test Peer',
            scope=self.scope,
            peer=self.peer_address,
            interface=self.interface,
        )

        with self.assertRaises(ValidationError):
            instance.full_clean()

    def test_conflicting_remote_as_and_remote_as_list_is_invalid(self):
        instance = self.model(
            name='Test Peer',
            scope=self.scope,
            peer=self.peer_address,
            remote_as=self.asn,
        )
        instance.save()
        instance.remote_as_list.add(self.asns[1])

        with self.assertRaises(ValidationError):
            instance.full_clean()

    def test_str_with_router(self):
        instance = self.model(scope=self.scope, peer=self.peer_address, remote_as=self.asn)
        self.assertEqual(str(instance), f'BGP Router → 10.0.0.1/24 ({self.asn})')

    def test_str_with_router_and_vrf(self):
        scope = BGPScope.objects.create(router=self.router, vrf=self.vrf)
        instance = self.model(scope=scope, peer=self.peer_address, remote_as=self.asn)
        self.assertEqual(str(instance), f'BGP Router [{self.vrf}] → 10.0.0.1/24 ({self.asn})')

    def test_str_with_unnamed_router(self):
        router = BGPRouter.objects.create(assigned_object=self.interface.device, asn=self.asn)
        scope = BGPScope.objects.create(router=router)
        instance = self.model(scope=scope, peer=self.peer_address)
        self.assertEqual(str(instance), f'{router} → 10.0.0.1/24')

    def test_str_without_scope(self):
        instance = self.model(peer=self.peer_address, remote_as=self.asn)
        self.assertEqual(str(instance), f'10.0.0.1/24 ({self.asn})')

    def test_str_with_interface(self):
        instance = self.model(scope=self.scope, interface=self.interface, remote_as=self.asn)
        self.assertEqual(str(instance), f'BGP Router → Ethernet1 ({self.asn})')

    def test_str_without_remote_as(self):
        instance = self.model(scope=self.scope, peer=self.peer_address)
        self.assertEqual(str(instance), 'BGP Router → 10.0.0.1/24')


class BGPPeerAddressFamilyTestCase(BGPPeerMixin, BGPAddressFamilyMixin, TestCase):
    model = BGPPeerAddressFamily

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()

    def test_model(self):
        instance = self.model(
            assigned_object=self.peer,
            address_family=self.af,
        )
        instance.full_clean()
        instance.save()
        self.assertIsInstance(instance, self.model)
        self.assertEqual(instance.assigned_object, self.peer)
        self.assertEqual(instance.address_family, self.af)
        self.assertEqual(str(instance), f'BGP Router → 10.0.0.1/24 ({self.af})')

    def test_unique_together(self):
        instance = self.model(
            assigned_object=self.peer,
            address_family=self.af,
        )
        instance.full_clean()
        instance.save()

        instance = self.model(
            assigned_object=self.peer,
            address_family=self.af,
        )

        with self.assertRaises(ValidationError):
            instance.full_clean()
        with self.assertRaises(IntegrityError):
            instance.save()


class BGPPeerTemplateTestCase(BGPAddressFamilyMixin, TestCase):
    model = BGPPeerTemplate

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()

    def test_model(self):
        instance = self.model(
            name='Peer Template',
        )
        instance.full_clean()
        instance.save()
        self.assertIsInstance(instance, self.model)
        self.assertEqual(str(instance), instance.name)

    def test_unique_together(self):
        instance = self.model(
            name='Peer Template',
            remote_as=self.asn,
        )
        instance.full_clean()
        instance.save()

        instance = self.model(
            name='Peer Template',
            remote_as=self.asn,
        )

        with self.assertRaises(ValidationError):
            instance.full_clean()
        with self.assertRaises(IntegrityError):
            instance.save()


class BGPPolicyTemplateTestCase(BGPAddressFamilyMixin, TestCase):
    model = BGPPolicyTemplate

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()

    def test_model(self):
        instance = self.model(
            name='Policy Template',
        )
        instance.full_clean()
        instance.save()
        self.assertIsInstance(instance, self.model)
        self.assertEqual(str(instance), instance.name)

    def test_unique_together(self):
        instance = self.model(
            name='Policy Template',
        )
        instance.full_clean()
        instance.save()

        instance = self.model(
            name='Policy Template',
        )

        with self.assertRaises(ValidationError):
            instance.full_clean()
        with self.assertRaises(IntegrityError):
            instance.save()


class BGPSessionTemplateTestCase(BGPAddressFamilyMixin, TestCase):
    model = BGPSessionTemplate

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()

    def test_model(self):
        instance = self.model(
            name='Session Template',
        )
        instance.full_clean()
        instance.save()
        self.assertIsInstance(instance, self.model)
        self.assertEqual(str(instance), instance.name)

    def test_unique_together(self):
        instance = self.model(
            name='Session Template',
        )
        instance.full_clean()
        instance.save()

        instance = self.model(
            name='Session Template',
        )

        with self.assertRaises(ValidationError):
            instance.full_clean()
        with self.assertRaises(IntegrityError):
            instance.save()


class BFDProfileTestCase(TestCase):
    model = BFDProfile

    @classmethod
    def setUpTestData(cls):
        super().setUpTestData()

    def test_model(self):
        instance = self.model(
            name='Test BFD Profile X',
            min_rx_int=60,
            min_tx_int=60,
            multiplier=3,
        )
        instance.full_clean()
        instance.save()
        self.assertIsInstance(instance, self.model)
        self.assertEqual(str(instance), instance.name)

    def test_unique_together(self):
        instance = self.model(
            name='Test BFD Profile X',
            min_rx_int=60,
            min_tx_int=60,
            multiplier=3,
        )
        instance.full_clean()
        instance.save()

        instance = self.model(
            name='Test BFD Profile X',
            min_rx_int=60,
            min_tx_int=60,
            multiplier=3,
        )

        with self.assertRaises(ValidationError):
            instance.full_clean()
        with self.assertRaises(IntegrityError):
            instance.save()
