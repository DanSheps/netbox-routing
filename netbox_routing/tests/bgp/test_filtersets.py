from django.test import TestCase

from ipam.models import ASN, RIR, IPAddress

from netbox_routing.filtersets.bgp import (
    BGPAddressFamilyFilterSet,
    BGPPeerAddressFamilyFilterSet,
    BGPPeerTemplateFilterSet,
)
from netbox_routing.models import (
    BGPAddressFamily,
    BGPPeer,
    BGPPeerAddressFamily,
    BGPPeerTemplate,
    BGPRouter,
    BGPScope,
)

__all__ = (
    'BGPPeerTemplateFilterSetTestCase',
    'BGPAddressFamilyFilterSetTestCase',
    'BGPPeerAddressFamilyFilterSetTestCase',
)


class BGPFilterSetDataMixin:
    @classmethod
    def setUpTestData(cls):
        rir = RIR.objects.create(name='RIR 1', slug='rir-1')
        asns = [ASN.objects.create(asn=65000 + i, rir=rir) for i in range(1, 3)]
        routers = [BGPRouter.objects.create(name=f'Router {i}', asn=asn) for i, asn in enumerate(asns, start=1)]
        cls.scopes = [BGPScope.objects.create(router=router) for router in routers]

        cls.address_families = [
            BGPAddressFamily.objects.create(scope=cls.scopes[0], address_family='ipv4-unicast'),
            BGPAddressFamily.objects.create(scope=cls.scopes[0], address_family='ipv6-unicast'),
            BGPAddressFamily.objects.create(scope=cls.scopes[1], address_family='ipv4-unicast'),
        ]

        cls.peer_templates = [
            BGPPeerTemplate.objects.create(name='Template 1'),
            BGPPeerTemplate.objects.create(name='Template 2'),
        ]

        addresses = [IPAddress.objects.create(address=f'192.0.2.{i}/32') for i in range(1, 4)]
        cls.peers = [
            BGPPeer.objects.create(scope=cls.scopes[0], peer=addresses[0], peer_group=cls.peer_templates[0]),
            BGPPeer.objects.create(scope=cls.scopes[0], peer=addresses[1], peer_group=cls.peer_templates[1]),
            BGPPeer.objects.create(scope=cls.scopes[1], peer=addresses[2]),
        ]

        cls.peer_address_families = [
            BGPPeerAddressFamily.objects.create(assigned_object=cls.peers[0], address_family=cls.address_families[0]),
            BGPPeerAddressFamily.objects.create(assigned_object=cls.peers[0], address_family=cls.address_families[1]),
            BGPPeerAddressFamily.objects.create(assigned_object=cls.peers[1], address_family=cls.address_families[0]),
            BGPPeerAddressFamily.objects.create(
                assigned_object=cls.peer_templates[0], address_family=cls.address_families[0]
            ),
        ]


class BGPPeerTemplateFilterSetTestCase(BGPFilterSetDataMixin, TestCase):
    queryset = BGPPeerTemplate.objects.all()
    filterset = BGPPeerTemplateFilterSet

    def test_peer_id(self):
        params = {'peer_id': [self.peers[0].pk]}
        filterset = self.filterset(params, self.queryset)
        self.assertTrue(filterset.is_valid(), filterset.errors)
        self.assertQuerySetEqual(filterset.qs, [self.peer_templates[0]], ordered=False)


class BGPAddressFamilyFilterSetTestCase(BGPFilterSetDataMixin, TestCase):
    queryset = BGPAddressFamily.objects.all()
    filterset = BGPAddressFamilyFilterSet

    def test_scope_id(self):
        params = {'scope_id': [self.scopes[0].pk]}
        filterset = self.filterset(params, self.queryset)
        self.assertTrue(filterset.is_valid(), filterset.errors)
        self.assertQuerySetEqual(filterset.qs, self.address_families[:2], ordered=False)


class BGPPeerAddressFamilyFilterSetTestCase(BGPFilterSetDataMixin, TestCase):
    queryset = BGPPeerAddressFamily.objects.all()
    filterset = BGPPeerAddressFamilyFilterSet

    def test_peer_id(self):
        params = {'peer_id': [self.peers[0].pk]}
        filterset = self.filterset(params, self.queryset)
        self.assertTrue(filterset.is_valid(), filterset.errors)
        self.assertQuerySetEqual(filterset.qs, self.peer_address_families[:2], ordered=False)
