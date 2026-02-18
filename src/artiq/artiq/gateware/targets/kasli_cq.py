#!/usr/bin/env python3

import argparse

from migen import *
from migen.genlib.resetsync import AsyncResetSynchronizer
from migen.genlib.cdc import MultiReg
from migen.genlib.io import DifferentialOutput

from misoc.interconnect.csr import *
from misoc.cores import gpio
from misoc.cores.a7_gtp import *
from misoc.targets.kasli import (
    BaseSoC, MiniSoC, soc_kasli_args, soc_kasli_argdict)
from misoc.integration.builder import builder_args, builder_argdict

from artiq.gateware.amp import AMPSoC
from artiq.gateware import rtio
from artiq.gateware.rtio.phy import ttl_simple, ttl_serdes_7series
from artiq.gateware import eem
from artiq.gateware.drtio.transceiver import gtp_7series
from artiq.gateware.drtio.siphaser import SiPhaser7Series
from artiq.gateware.drtio.rx_synchronizer import XilinxRXSynchronizer
from artiq.gateware.drtio import *
from artiq.build_soc import *

from artiq.gateware.targets.kasli import StandaloneBase, MasterBase, SatelliteBase



class CQTest(StandaloneBase):
    """
    ColdQuanta test variant configuration
    """

    def __init__(self, hw_rev=None, **kwargs):
        if hw_rev is None:
            hw_rev = "v1.1"
        StandaloneBase.__init__(self, hw_rev=hw_rev, **kwargs)

        self.config["SI5324_AS_SYNTHESIZER"] = None
        # self.config["SI5324_EXT_REF"] = None
        self.config["RTIO_FREQUENCY"] = "125.0"
        if hw_rev == "v1.0":
            # EEM clock fan-out from Si5324, not MMCX
            self.comb += self.platform.request("clk_sel").eq(1)

        self.rtio_channels = []
        eem.DIO.add_std(self, 7, ttl_serdes_7series.InOut_8X, ttl_serdes_7series.Output_8X)
        eem.Zotino.add_std(self, 0, ttl_serdes_7series.Output_8X)
        eem.Urukul.add_std(self, 1, 2, ttl_serdes_7series.Output_8X)
        eem.Urukul.add_std(self, 3, 4, ttl_serdes_7series.Output_8X)
        eem.Sampler.add_std(self, 5, 6, ttl_serdes_7series.Output_8X)

        for i in (1, 2):
            sfp_ctl = self.platform.request("sfp_ctl", i)
            phy = ttl_simple.Output(sfp_ctl.led)
            self.submodules += phy
            self.rtio_channels.append(rtio.Channel.from_phy(phy))

        self.config["HAS_RTIO_LOG"] = None
        self.config["RTIO_LOG_CHANNEL"] = len(self.rtio_channels)
        self.rtio_channels.append(rtio.LogChannel())

        self.add_rtio(self.rtio_channels)


class CQAQuAPrimary(MasterBase):
    """
    ColdQuanta AQuA variant configuration
    """

    def __init__(self, hw_rev=None, **kwargs):
        if hw_rev is None:
            hw_rev = "v1.1"
        MasterBase.__init__(self, rtio_clk_freq=125e6, hw_rev=hw_rev, **kwargs)

        self.rtio_channels = []
        #self.grabber_csr_group = []

        # EEM0 is open
        #eem.Grabber.add_std(self, 0)
        eem.Urukul.add_std(self, 1, 2, ttl_serdes_7series.Output_8X)
        eem.Urukul.add_std(self, 3, 4, ttl_serdes_7series.Output_8X)
        eem.Urukul.add_std(self, 5, 6, ttl_serdes_7series.Output_8X)
        # only run with 1 EEM channel because we are low on resources: MFE 5/2019
        eem.Sampler.add_std(self, 7, None, ttl_serdes_7series.Output_8X)
        # MFE 11/16/2020: added new channels
        eem.Urukul.add_std(self, 8, 9, ttl_serdes_7series.Output_8X)
        eem.Sampler.add_std(self, 10, None, ttl_serdes_7series.Output_8X)
        
        for i in (0, 1):
            phy = ttl_simple.Output(self.platform.request("user_led", i))
            self.submodules += phy
            self.rtio_channels.append(rtio.Channel.from_phy(phy))

        self.config["HAS_RTIO_LOG"] = None
        self.config["RTIO_LOG_CHANNEL"] = len(self.rtio_channels)
        self.rtio_channels.append(rtio.LogChannel())
        self.add_rtio(self.rtio_channels)

        #self.config["HAS_GRABBER"] = None
        #self.add_csr_group("grabber", self.grabber_csr_group)
        #self.platform.add_false_path_constraints(
        #    self.rtio_crg.cd_rtio.clk, self.grabber0.deserializer.cd_cl.clk)


class CQAQuASecondary(SatelliteBase):
    def __init__(self, hw_rev=None, **kwargs):
        if hw_rev is None:
            hw_rev = "v1.1"
        SatelliteBase.__init__(self, rtio_clk_freq=125e6, hw_rev=hw_rev, **kwargs)

        self.rtio_channels = []
        self.grabber_csr_group = []

        eem.DIO.add_std(self, 0,
            ttl_serdes_7series.InOut_8X, ttl_serdes_7series.Output_8X)
        for i in range(1, 5):
            eem.DIO.add_std(self, i,
                ttl_serdes_7series.Output_8X, ttl_serdes_7series.Output_8X)

        eem.Zotino.add_std(self, 5, ttl_serdes_7series.Output_8X)
        # only run with 1 EEM channel because we are low on resources: MFE 5/2019
        eem.Sampler.add_std(self, 6, None, ttl_serdes_7series.Output_8X)
        eem.Grabber.add_std(self, 7)

        for i in (0, 1):
            phy = ttl_simple.Output(self.platform.request("user_led", i))
            self.submodules += phy
            self.rtio_channels.append(rtio.Channel.from_phy(phy))

        self.add_rtio(self.rtio_channels)

        self.config["HAS_GRABBER"] = None
        self.add_csr_group("grabber", self.grabber_csr_group)
        self.platform.add_false_path_constraints(
           self.drtio_transceiver.gtps[0].txoutclk, self.grabber0.deserializer.cd_cl.clk)


class HilbertPrimary(MasterBase):
    """
    ColdQuanta Hilbert Primary variant configuration
    """

    def __init__(self, hw_rev=None, **kwargs):
        if hw_rev is None:
            hw_rev = "v1.1"
        MasterBase.__init__(self, rtio_clk_freq=125e6, hw_rev=hw_rev, **kwargs)

        self.rtio_channels = []

        eem.DIO.add_std(self, 0, ttl_serdes_7series.InOut_8X, ttl_serdes_7series.InOut_8X)
        eem.DIO.add_std(self, 1, ttl_serdes_7series.Output_8X, ttl_serdes_7series.Output_8X)
        eem.DIO.add_std(self, 2, ttl_serdes_7series.Output_8X, ttl_serdes_7series.Output_8X)
        # EEM 3 is open
        eem.Urukul.add_std(self, 4, 5, ttl_serdes_7series.Output_8X)
        eem.Urukul.add_std(self, 6, 7, ttl_serdes_7series.Output_8X)
        eem.Sampler.add_std(self, 8, None, ttl_serdes_7series.Output_8X)
        eem.Sampler.add_std(self, 9, None, ttl_serdes_7series.Output_8X)
        eem.Sampler.add_std(self, 10, None, ttl_serdes_7series.Output_8X)
        eem.Zotino.add_std(self, 11, ttl_serdes_7series.Output_8X)

        for i in (0, 1):
            phy = ttl_simple.Output(self.platform.request("user_led", i))
            self.submodules += phy
            self.rtio_channels.append(rtio.Channel.from_phy(phy))

        self.config["HAS_RTIO_LOG"] = None
        self.config["RTIO_LOG_CHANNEL"] = len(self.rtio_channels)
        self.rtio_channels.append(rtio.LogChannel())
        self.add_rtio(self.rtio_channels)


class HilbertPrimaryExtension(SatelliteBase):
    """
    ColdQuanta Hilbert Primary Extension variant configuration
    """
    def __init__(self, hw_rev=None, **kwargs):
        if hw_rev is None:
            hw_rev = "v1.1"
        SatelliteBase.__init__(self, rtio_clk_freq=125e6, hw_rev=hw_rev, **kwargs)

        self.rtio_channels = []
        self.grabber_csr_group = []

        eem.DIO.add_std(self, 0, ttl_serdes_7series.Output_8X, ttl_serdes_7series.Output_8X)
        eem.Urukul.add_std(self, 1, 2, ttl_serdes_7series.Output_8X)
        eem.Urukul.add_std(self, 3, 4, ttl_serdes_7series.Output_8X)
        eem.Urukul.add_std(self, 5, 6, ttl_serdes_7series.Output_8X)
        eem.Urukul.add_std(self, 7, 8, ttl_serdes_7series.Output_8X)
        eem.Sampler.add_std(self, 9, None, ttl_serdes_7series.Output_8X)
        eem.Zotino.add_std(self, 10, ttl_serdes_7series.Output_8X)
        eem.Grabber.add_std(self, 11)

        for i in (0, 1):
            phy = ttl_simple.Output(self.platform.request("user_led", i))
            self.submodules += phy
            self.rtio_channels.append(rtio.Channel.from_phy(phy))

        self.add_rtio(self.rtio_channels)

        self.config["HAS_GRABBER"] = None
        self.add_csr_group("grabber", self.grabber_csr_group)
        self.platform.add_false_path_constraints(
           self.drtio_transceiver.gtps[0].txoutclk, self.grabber0.deserializer.cd_cl.clk)


class HilbertSecondary(SatelliteBase):
    """
    ColdQuanta Hilbert Secondary variant configuration
    """
    def __init__(self, hw_rev=None, **kwargs):
        if hw_rev is None:
            hw_rev = "v1.1"
        SatelliteBase.__init__(self, rtio_clk_freq=125e6, hw_rev=hw_rev, **kwargs)

        self.rtio_channels = []

        eem.DIO.add_std(self, 0, ttl_serdes_7series.InOut_8X, ttl_serdes_7series.InOut_8X)
        eem.DIO.add_std(self, 1, ttl_serdes_7series.Output_8X, ttl_serdes_7series.Output_8X)
        eem.Urukul.add_std(self, 2, 3, ttl_serdes_7series.Output_8X)
        eem.Urukul.add_std(self, 4, 5, ttl_serdes_7series.Output_8X)
        eem.Urukul.add_std(self, 6, 7, ttl_serdes_7series.Output_8X)
        # EEM 8-9 (2 slots...) open
        eem.Sampler.add_std(self, 10, None, ttl_serdes_7series.Output_8X)
        eem.Zotino.add_std(self, 11, ttl_serdes_7series.Output_8X)

        for i in (0, 1):
            phy = ttl_simple.Output(self.platform.request("user_led", i))
            self.submodules += phy
            self.rtio_channels.append(rtio.Channel.from_phy(phy))

        self.add_rtio(self.rtio_channels)


VARIANTS = {cls.__name__.lower(): cls for cls in [
    CQTest, CQAQuAPrimary, CQAQuASecondary,
    HilbertPrimary, HilbertPrimaryExtension, HilbertSecondary
]}


def main():
    parser = argparse.ArgumentParser(
        description="ARTIQ device binary builder for Kasli systems")
    builder_args(parser)
    soc_kasli_args(parser)
    parser.set_defaults(output_dir="artiq_kasli")
    parser.add_argument("-V", "--variant", default="cqaquaprimary",
                        help="variant: {} (default: %(default)s)".format(
                            "/".join(sorted(VARIANTS.keys()))))
    args = parser.parse_args()

    variant = args.variant.lower()
    try:
        cls = VARIANTS[variant]
    except KeyError:
        raise SystemExit("Invalid variant (-V/--variant)")

    soc = cls(**soc_kasli_argdict(args))
    build_artiq_soc(soc, builder_argdict(args))


if __name__ == "__main__":
    main()
