# Asset attribution and reuse

- **Franka Robotics GmbH**. [franka_description](https://github.com/frankarobotics/franka_description/tree/7aeeddc449edf8d62b594f9e36a81da53e7796f9) under [Apache 2.0](robots/fr3/LICENSE). See the [original notice](robots/fr3/NOTICE) and [conversion notes](robots/fr3/README.md). The workcell preview uses this model and the Rigyd compound microscope with simplified materials.
- **Rigyd Inc.** [SimReady manipulation assets](https://huggingface.co/datasets/rigyd/simready-manipulation-assets), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The 10 bundles in packages/ preserve the original ZIP bytes. Filenames omit the lab_ prefix. Each source URL, archive SHA-256 and extracted root layer is in [catalog.json](catalog.json). Additional USD scenes reference the extracted assets. The finger preview changes visibility in its own layer.
- **NVIDIA Corporation**. OmniPBR MDL files in the original bundles retain their copyright notices, redistribution conditions and disclaimers. These notices apply to those files.
- **MBZUAI ChemLab-Assets**. [Original catalog](https://github.com/mbzuai-nlp/ChemLab-Assets/blob/main/catalog/catalog.csv) and [license notice](https://github.com/mbzuai-nlp/ChemLab-Assets/blob/main/LICENSE-ASSETS.md). The separate [research source list](docs/chemlab-sources.json) includes selected, shortened and reorganized metadata under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/). ChemLab model files are hosted upstream and are not bundled. Check the upstream notices for third-party terms.

The three optical interface mock-ups in fixtures/ are original synthetic geometries. No vendor geometry or product specifications are represented by these interfaces.

Source snapshot assembled on 2026-12-12. Upstream main branches may change. These terms apply to the identified assets and metadata. No blanket license for the original project code is granted here.
