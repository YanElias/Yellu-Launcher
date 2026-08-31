/* =========================================================
   NAVEGAÇÃO — YELLU LAUNCHER
========================================================= */

import * as THREE from './lib/three.module.js';

document.addEventListener("DOMContentLoaded", () => {

    const API_BASE = "http://127.0.0.1:8765";

    console.log("Yellu Launcher: DOM carregado");

    async function apiRequest(path, options = {}) {

        const response = await fetch(
            `${API_BASE}${path}`,
            {
                headers: {
                    "Accept": "application/json",
                    ...(options.headers || {})
                },
                ...options
            }
        );

        const text = await response.text();

        if (!text) {
            return null;
        }

        try {
            return JSON.parse(text);
        } catch (error) {
            return text;
        }

    }

    const pages = document.querySelectorAll(".page");

    const navigationButtons = document.querySelectorAll(
        ".nav-button, .profile-mini, .settings-mini"
    );

    const pageTitle = document.getElementById("pageTitle");
    const pageSubtitle = document.getElementById("pageSubtitle");

    const pageInfo = {
        play: {
            title: "Jogar",
            subtitle: "Inicie o Minecraft"
        },

        instances: {
            title: "Instâncias",
            subtitle: "Gerencie suas instalações"
        },

        mods: {
            title: "Mods",
            subtitle: "Personalize seu Minecraft"
        },

        profile: {
            title: "Perfil",
            subtitle: "Sua conta e sua skin"
        },

        settings: {
            title: "Configurações",
            subtitle: "Configure o launcher"
        }
    };


    /* =====================================================
       ABRIR PÁGINA
    ===================================================== */

    function openPage(name) {

        console.log("Abrindo página:", name);

        const page = document.getElementById(name);

        if (!page) {
            console.error("Página não encontrada:", name);
            return;
        }


        pages.forEach(pageElement => {
            pageElement.classList.remove("active");
        });


        page.classList.add("active");


        navigationButtons.forEach(button => {
            button.classList.remove("active");
        });


        navigationButtons.forEach(button => {

            if (button.dataset.page === name) {
                button.classList.add("active");
            }

        });


        if (pageInfo[name]) {

            if (pageTitle) {
                pageTitle.textContent =
                    pageInfo[name].title;
            }

            if (pageSubtitle) {
                pageSubtitle.textContent =
                    pageInfo[name].subtitle;
            }

        }


        localStorage.setItem(
            "yellu-page",
            name
        );

    }


    /* =====================================================
       SIDEBAR
    ===================================================== */

    navigationButtons.forEach(button => {

        console.log(
            "Botão encontrado:",
            button.dataset.page
        );


        button.addEventListener("click", event => {

            event.preventDefault();

            const page =
                button.dataset.page;


            if (!page) {

                console.warn(
                    "Botão sem data-page:",
                    button
                );

                return;

            }


            openPage(page);

        });

    });


    /* =====================================================
       PÁGINA SALVA
    ===================================================== */

    const savedPage =
        localStorage.getItem("yellu-page");


    if (
        savedPage &&
        document.getElementById(savedPage)
    ) {

        openPage(savedPage);

    } else {

        openPage("play");

    }



    /* =====================================================
       FUNÇÕES DAS INSTÂNCIAS
    ===================================================== */

    let yelluInstances =
        JSON.parse(
            localStorage.getItem("yellu-instances") || "null"
        );


    if (!Array.isArray(yelluInstances) || yelluInstances.length === 0) {

        yelluInstances = [];
        saveYelluInstances();

    }


    let selectedInstanceId =
        localStorage.getItem(
            "yellu-selected-instance"
        );


    /* =====================================================
       GARANTIR INSTÂNCIA VÁLIDA
    ===================================================== */

    if (
        yelluInstances.length > 0 &&
        !yelluInstances.some(
            instance =>
                instance.id === selectedInstanceId
        )
    ) {

        selectedInstanceId =
            yelluInstances[0]?.id || null;

        saveSelectedInstance();

    }

    if (yelluInstances.length === 0) {
        selectedInstanceId = null;
    }


    /* =====================================================
       SALVAR INSTÂNCIAS
    ===================================================== */

    function saveYelluInstances() {

        localStorage.setItem(
            "yellu-instances",
            JSON.stringify(yelluInstances)
        );

        apiRequest("/api/instances", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                instances: yelluInstances,
                selectedInstanceId
            })
        }).catch(() => {});

    }


    /* =====================================================
       SALVAR SELEÇÃO
    ===================================================== */

    function saveSelectedInstance() {

        if (!selectedInstanceId) {
            return;
        }

        localStorage.setItem(
            "yellu-selected-instance",
            selectedInstanceId
        );

        apiRequest("/api/instances", {
            method: "POST",
            headers: {
                "Content-Type": "application/json"
            },
            body: JSON.stringify({
                instances: yelluInstances,
                selectedInstanceId
            })
        }).catch(() => {});

    }

    function readLocalProfile() {

        try {
            const raw = localStorage.getItem("yellu-profile");
            if (!raw) {
                return {
                    profile: {
                        name: "YelluPlayer",
                        uuid: "00000000-0000-0000-0000-000000000000"
                    },
                    skin: {
                        enabled: true,
                        file: "skins/skin.png",
                        model: "classic"
                    }
                };
            }
            return JSON.parse(raw);
        } catch (error) {
            return {
                profile: {
                    name: "YelluPlayer",
                    uuid: "00000000-0000-0000-0000-000000000000"
                },
                skin: {
                    enabled: true,
                    file: "skins/skin.png",
                    model: "classic"
                }
            };
        }

    }

    function hydrateProfileUI(profileData) {

        const profile = profileData?.profile || {};
        const skin = profileData?.skin || {};

        const usernameInput = document.getElementById("usernameInput");
        const uuidInput = document.getElementById("uuidInput");
        const profileName = document.getElementById("profileName");
        const profileUuid = document.getElementById("profileUuid");
        const miniUsername = document.getElementById("miniUsername");
        const skinState = document.getElementById("skinState");
        const skinFileName = document.getElementById("skinFileName");
        const skinFilePath = document.getElementById("skinFilePath");

        const name = profile.name || "YelluPlayer";
        const uuid = profile.uuid || "00000000-0000-0000-0000-000000000000";

        if (usernameInput) usernameInput.value = name;
        if (uuidInput) uuidInput.value = uuid;
        if (profileName) profileName.textContent = name;
        if (profileUuid) profileUuid.textContent = uuid;
        if (miniUsername) miniUsername.textContent = name;
        if (skinState) {
            const isActive = skin.enabled !== false;
            skinState.innerHTML = isActive
                ? '<span class="material-symbols-rounded">check_circle</span>Ativa'
                : '<span class="material-symbols-rounded">block</span>Inativa';
        }
        if (skinFileName) {
            skinFileName.textContent = skin.file ? skin.file.split("/").pop() || "skin.png" : "skin.png";
        }
        if (skinFilePath) {
            skinFilePath.textContent = skin.file ? `data/${skin.file}` : "data/skins/skin.png";
        }

        localStorage.setItem("yellu-profile", JSON.stringify(profileData));

        // Update 3D preview
        try {
            renderSkinPreview(profileData);
        } catch (e) {
            console.warn('Falha ao renderizar skin preview', e);
        }

    }


    // ================= SKIN PREVIEW (three.js) =================

    let skinViewer = null;

    function initSkinViewer() {
        const container = document.getElementById('skinPreview3D');
        if (!container || skinViewer) return;

        const width = container.clientWidth || 320;
        const height = container.clientHeight || 320;

        const scene = new THREE.Scene();
        const camera = new THREE.PerspectiveCamera(45, width / height, 0.1, 1000);
        camera.position.z = 2;

        const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
        renderer.setSize(width, height);
        container.appendChild(renderer.domElement);

        // Simple blocky player model (head, body, arms, legs)
        const player = new THREE.Group();

        const defaultMaterial = new THREE.MeshBasicMaterial({ color: 0xffffff });

        // head
        const head = new THREE.Mesh(new THREE.BoxGeometry(0.5, 0.5, 0.5), defaultMaterial);
        head.position.set(0, 0.9, 0);
        player.add(head);

        // body
        const body = new THREE.Mesh(new THREE.BoxGeometry(0.6, 0.8, 0.3), defaultMaterial);
        body.position.set(0, 0.3, 0);
        player.add(body);

        // left arm
        const leftArm = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.7, 0.18), defaultMaterial);
        leftArm.position.set(-0.45, 0.35, 0);
        player.add(leftArm);

        // right arm
        const rightArm = new THREE.Mesh(new THREE.BoxGeometry(0.18, 0.7, 0.18), defaultMaterial);
        rightArm.position.set(0.45, 0.35, 0);
        player.add(rightArm);

        // left leg
        const leftLeg = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.7, 0.2), defaultMaterial);
        leftLeg.position.set(-0.15, -0.6, 0);
        player.add(leftLeg);

        // right leg
        const rightLeg = new THREE.Mesh(new THREE.BoxGeometry(0.2, 0.7, 0.2), defaultMaterial);
        rightLeg.position.set(0.15, -0.6, 0);
        player.add(rightLeg);

        scene.add(player);

        let dragging = false;
        let lastX = 0;

        renderer.domElement.addEventListener('pointerdown', e => { dragging = true; lastX = e.clientX; });
        window.addEventListener('pointerup', () => { dragging = false; });
        window.addEventListener('pointermove', e => {
            if (!dragging) return;
            const dx = e.clientX - lastX;
            lastX = e.clientX;
            player.rotation.y += dx * 0.01;
        });

        function animate() {
            requestAnimationFrame(animate);
            renderer.render(scene, camera);
        }

        animate();

        skinViewer = { scene, camera, renderer, player, parts: { head, body, leftArm, rightArm, leftLeg, rightLeg }, material: defaultMaterial };
    }

    function renderSkinPreview(profileData) {
        initSkinViewer();
        if (!skinViewer) return;

        const skinFile = profileData?.skin?.file;
        const url = skinFile ? `${API_BASE}/data/${skinFile}` : `${API_BASE}/data/skins/skin.png`;

        const loader = new THREE.TextureLoader();
        loader.crossOrigin = '';
        loader.load(url, texture => {
            const mat = new THREE.MeshBasicMaterial({ map: texture });
            Object.values(skinViewer.parts).forEach(part => {
                part.material = mat;
            });
            skinViewer.material = mat;
        }, undefined, err => {
            console.warn('Erro ao carregar textura da skin:', err);
        });
    }

    // Upload / remove handlers
    async function setupSkinControls() {
        const input = document.getElementById('skinInput');
        const removeBtn = document.getElementById('removeSkin');

        if (input) {
            input.addEventListener('change', async () => {
                const file = input.files && input.files[0];
                if (!file) return;
                const reader = new FileReader();
                reader.onload = async () => {
                    const dataUrl = reader.result;
                    const filename = 'skin.png';
                    try {
                        const res = await apiRequest('/api/upload-skin', {
                            method: 'POST',
                            headers: { 'Content-Type': 'application/json' },
                            body: JSON.stringify({ filename, data: dataUrl })
                        });

                        if (res && res.ok) {
                            await loadProfileFromBackend();
                        } else {
                            console.error('Upload falhou', res);
                        }
                    } catch (e) {
                        console.error('Erro ao enviar skin:', e);
                    }
                };
                reader.readAsDataURL(file);
            });
        }

        if (removeBtn) {
            removeBtn.addEventListener('click', async () => {
                try {
                    const profileData = readLocalProfile();
                    profileData.skin = profileData.skin || {};
                    profileData.skin.file = null;

                    const res = await apiRequest('/api/profile', {
                        method: 'POST',
                        headers: { 'Content-Type': 'application/json' },
                        body: JSON.stringify({ skin: { file: null } })
                    });

                    if (res && res.ok) {
                        await loadProfileFromBackend();
                    } else {
                        localStorage.setItem('yellu-profile', JSON.stringify(profileData));
                        hydrateProfileUI(profileData);
                    }
                } catch (e) {
                    console.error('Erro ao remover skin:', e);
                }
            });
        }

    }

    async function loadProfileFromBackend() {

        try {
            const profile = await apiRequest("/api/profile");
            if (profile && typeof profile === "object") {
                hydrateProfileUI(profile);
                return profile;
            }
        } catch (error) {
            console.warn("Backend de perfil indisponível, usando localStorage.", error);
        }

        const fallback = readLocalProfile();
        hydrateProfileUI(fallback);
        return fallback;

    }

    async function loadLauncherState() {

        try {
            const response = await apiRequest("/api/state");

            if (response && Array.isArray(response.instances)) {
                yelluInstances = response.instances;
            }

            if (response && response.selectedInstanceId) {
                selectedInstanceId = response.selectedInstanceId;
            }

            if (Array.isArray(yelluInstances)) {
                localStorage.setItem(
                    "yellu-instances",
                    JSON.stringify(yelluInstances)
                );
            }

            if (selectedInstanceId) {
                localStorage.setItem(
                    "yellu-selected-instance",
                    selectedInstanceId
                );
            }

        } catch (error) {
            console.warn("Backend indisponível, usando localStorage.", error);
        }

    }


    /* =====================================================
       PEGAR INSTÂNCIA SELECIONADA
    ===================================================== */

    function getSelectedInstance() {

        return yelluInstances.find(
            instance =>
                instance.id === selectedInstanceId
        );

    }


    /* =====================================================
       SELECIONAR INSTÂNCIA
    ===================================================== */

    function selectYelluInstance(id) {

        const instance =
            yelluInstances.find(
                item => item.id === id
            );


        if (!instance) {
            return;
        }


        selectedInstanceId =
            instance.id;


        saveSelectedInstance();

        updateYelluInstanceUI();


        console.log(
            "Instância selecionada:",
            instance
        );

    }


    /* =====================================================
       ATUALIZAR INTERFACE
    ===================================================== */

    function syncVersionSelectOptions() {

        const versionSelect =
            document.getElementById(
                "versionSelect"
            );

        if (!versionSelect) {
            return;
        }

        const currentValue =
            versionSelect.value;

        versionSelect.innerHTML = yelluInstances
            .map(instance => `
                <option value="${instance.id}">
                    ${escapeYelluHTML(instance.name)} • ${escapeYelluHTML(instance.version)}
                </option>
            `)
            .join("");

        const selectedValue =
            selectedInstanceId ||
            yelluInstances[0]?.id ||
            currentValue;

        if (selectedValue) {
            versionSelect.value = selectedValue;
        }

        versionSelect.onchange = event => {
            const id = event.target.value;
            if (id) {
                selectYelluInstance(id);
            }
        };

    }


    function updateYelluInstanceUI() {

        const selected =
            getSelectedInstance();


        if (!selected) {
            return;
        }


        const selectedName =
            document.getElementById(
                "selectedInstanceName"
            );


        const selectedVersion =
            document.getElementById(
                "selectedInstanceVersion"
            );


        if (selectedName) {

            selectedName.textContent =
                selected.name;

        }


        if (selectedVersion) {

            selectedVersion.textContent =
                `Minecraft Java Edition ${selected.version}`;

        }

        syncVersionSelectOptions();

        const versionSelect =
            document.getElementById(
                "versionSelect"
            );


        if (versionSelect) {
            versionSelect.value = selected.id;
        }


        /* =================================================
           CARDS
        ================================================= */

        document
            .querySelectorAll(".instance-card")
            .forEach(card => {

                card.classList.remove("selected");

                const button =
                    card.querySelector(".instance-play");


                if (
                    button &&
                    button.dataset.instanceId ===
                    selected.id
                ) {

                    card.classList.add("selected");

                }

            });


        /* =================================================
           QUICK INFO
        ================================================= */

        const quickInfo =
            document.querySelectorAll(
                ".quick-info .info-item"
            );


        if (quickInfo.length >= 2) {

            const instanceInfo =
                quickInfo[1];


            const text =
                instanceInfo.querySelector(
                    "span:last-child"
                );


            if (text) {

                text.textContent =
                    selected.name;

            }

        }

    }


    /* =====================================================
       CONFIGURAR CARDS
    ===================================================== */

   function setupInstanceCards() {

    document
        .querySelectorAll(".instance-card")
        .forEach(card => {

            // Compatibilidade: algumas marcações antigas usam `data-version`.
            let instanceId = card.dataset.instanceId || card.dataset.instanceId || card.dataset.version;

            // Tentar obter do botão interno se ainda não encontrado
            if (!instanceId) {
                const btn = card.querySelector('.instance-play');
                instanceId = btn?.dataset.instanceId || btn?.dataset.version || null;
            }

            if (!instanceId) {
                // sem id — ignore sem logar avisos ruidosos
                return;
            }

            card.addEventListener("click", event => {

                if (
                    event.target.closest(".instance-play") ||
                    event.target.closest(".more-button")
                ) {
                    return;
                }

                selectYelluInstance(instanceId);

            });

        });

}

    async function loadAvailableVersions() {
        const select = document.getElementById("newInstanceVersion");
        if (!select) return;

        try {
            const response = await apiRequest("/api/versions");
            const versions = Array.isArray(response?.versions) ? response.versions : [];

            if (!versions.length) {
                select.innerHTML = '<option value="1.20.1">Minecraft 1.20.1</option>';
                return;
            }

            const preferred = ["1.20.1", "1.19.2", "1.18.2", "1.16.5", "1.12.2", "1.8.9"];
            const valid = versions
                .map(item => item.id)
                .filter(Boolean)
                .filter((id, index, all) => all.indexOf(id) === index)
                .filter(id => !id.includes("snapshot") || preferred.includes(id));

            const options = [...preferred.filter(id => valid.includes(id)), ...valid.filter(id => !preferred.includes(id))]
                .slice(0, 20)
                .map(id => `<option value="${escapeYelluHTML(id)}">Minecraft ${escapeYelluHTML(id)}</option>`)
                .join("");

            select.innerHTML = options || '<option value="1.20.1">Minecraft 1.20.1</option>';

            if (![...select.options].some(option => option.value === "1.20.1")) {
                select.value = select.options[0]?.value || "1.20.1";
            }
        } catch (error) {
            console.warn("Não foi possível carregar versões do backend:", error);
            select.innerHTML = '<option value="1.20.1">Minecraft 1.20.1</option>';
        }
    }

    /* =====================================================
       MODAL
    ===================================================== */

    function createInstanceModal() {

        if (
            document.getElementById(
                "yelluInstanceModal"
            )
        ) {

            return;

        }


        const modal =
            document.createElement("div");


        modal.id =
            "yelluInstanceModal";


        modal.className =
            "modal-overlay";


        modal.innerHTML = `

            <div class="instance-modal">

                <button
                    class="modal-close"
                    id="closeInstanceModal"
                    type="button"
                    aria-label="Fechar"
                >

                    <span class="material-symbols-rounded">
                        close
                    </span>

                </button>


                <div class="modal-icon">

                    <span class="material-symbols-rounded">
                        view_in_ar
                    </span>

                </div>


                <span class="eyebrow">
                    MINECRAFT
                </span>


                <h2>
                    Nova instância
                </h2>


                <p>
                    Crie uma nova instalação do Minecraft.
                </p>


                <label
                    class="form-label"
                    for="newInstanceName"
                >
                    NOME
                </label>

                <input
                    class="text-input"
                    id="newInstanceName"
                    type="text"
                    maxlength="32"
                    value="Minha instância"
                    autocomplete="off"
                >


                <label
                    class="form-label"
                    for="newInstanceVersion"
                >
                    VERSÃO
                </label>

                <select
                    class="settings-select"
                    id="newInstanceVersion"
                >
                    <option value="1.20.1">Minecraft 1.20.1</option>
                </select>


                <label
                    class="form-label"
                    for="newInstanceLoader"
                >
                    LOADER
                </label>

                <select
                    class="settings-select"
                    id="newInstanceLoader"
                >

                    <option value="Vanilla">
                        Vanilla
                    </option>

                    <option value="Fabric">
                        Fabric
                    </option>

                    <option value="Forge">
                        Forge
                    </option>

                </select>


                <label
                    class="form-label"
                    for="newInstanceMemory"
                >
                    MEMÓRIA
                </label>

                <select
                    class="settings-select"
                    id="newInstanceMemory"
                >

                    <option value="1024">
                        1 GB
                    </option>

                    <option value="2048" selected>
                        2 GB
                    </option>

                    <option value="4096">
                        4 GB
                    </option>

                    <option value="6144">
                        6 GB
                    </option>

                </select>


                <div class="modal-actions">

                    <button
                        class="button secondary"
                        id="cancelInstanceModal"
                        type="button"
                    >
                        Cancelar
                    </button>


                    <button
                        class="button primary"
                        id="createInstanceButton"
                        type="button"
                    >

                        <span class="material-symbols-rounded">
                            add
                        </span>

                        Criar instância

                    </button>

                </div>

            </div>

        `;


        document.body.appendChild(modal);


        document
            .getElementById(
                "closeInstanceModal"
            )
            .addEventListener(
                "click",
                closeInstanceModal
            );


        document
            .getElementById(
                "cancelInstanceModal"
            )
            .addEventListener(
                "click",
                closeInstanceModal
            );


        modal.addEventListener(
            "click",
            event => {

                if (
                    event.target === modal
                ) {

                    closeInstanceModal();

                }

            }
        );


        document
            .getElementById(
                "createInstanceButton"
            )
            .addEventListener(
                "click",
                createYelluInstance
            );


        /* ESC fecha */

        document.addEventListener(
            "keydown",
            event => {

                if (
                    event.key === "Escape" &&
                    modal.classList.contains("active")
                ) {

                    closeInstanceModal();

                }

            }
        );

    }


    /* =====================================================
       ABRIR MODAL
    ===================================================== */

    async function openInstanceModal() {

        createInstanceModal();

        const modal = document.getElementById("yelluInstanceModal");
        if (modal) {
            modal.classList.add("active");
        }

        await loadAvailableVersions();

        setTimeout(() => {
            const input = document.getElementById("newInstanceName");
            if (input) {
                input.focus();
                input.select();
            }
        }, 100);

    }


    /* =====================================================
       FECHAR MODAL
    ===================================================== */

    function closeInstanceModal() {

        const modal =
            document.getElementById(
                "yelluInstanceModal"
            );


        if (modal) {

            modal.classList.remove("active");

        }

    }


    /* =====================================================
       CRIAR INSTÂNCIA
    ===================================================== */

    async function createYelluInstance() {

        const nameInput = document.getElementById("newInstanceName");
        const versionInput = document.getElementById("newInstanceVersion");
        const loaderInput = document.getElementById("newInstanceLoader");
        const memoryInput = document.getElementById("newInstanceMemory");
        const createButton = document.getElementById("createInstanceButton");

        if (!nameInput || !versionInput || !loaderInput || !memoryInput || !createButton) {
            return;
        }

        let name = nameInput.value.trim();
        const version = versionInput.value;
        const loader = loaderInput.value;
        const memory = Number(memoryInput.value);

        if (!name) {
            name = `Yellu ${version}`;
        }

        name = name.substring(0, 32);
        const createWithoutInstall = document.getElementById('createWithoutInstall')?.checked;

        createButton.disabled = true;
        createButton.innerHTML = `<span class="material-symbols-rounded">${createWithoutInstall ? 'add' : 'download'}</span>${createWithoutInstall ? 'Criando...' : 'Instalando...'}`;

        try {
            if (createWithoutInstall) {
                const response = await apiRequest('/api/create-instance', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ name, version, loader, memory })
                });

                if (!response || !response.ok) {
                    throw new Error(response?.message || 'Falha ao criar instância.');
                }

                // update local state
                await loadLauncherState();
                selectedInstanceId = response.instance?.id || selectedInstanceId;
                saveSelectedInstance();

                closeInstanceModal();
                renderYelluInstances();
                updateYelluInstanceUI();

                const playStatus = document.getElementById('playStatus');
                if (playStatus) playStatus.textContent = `Instância ${name} criada.`;

            } else {
                // existing install flow
                const response = await apiRequest('/api/install', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ versionId: version, instanceName: name, loader, memory })
                });

                if (!response || !response.ok) {
                    throw new Error(response?.message || 'Falha ao iniciar a instalação.');
                }

                // Poll install status
                createButton.innerHTML = '<span class="material-symbols-rounded">download</span>Instalando... 0%';

                let finished = false;
                while (!finished) {
                    await new Promise(r => setTimeout(r, 1000));
                    const status = await apiRequest('/api/install-status').catch(() => null);
                    if (status) {
                        const pct = status.percent || 0;
                        createButton.innerHTML = `<span class="material-symbols-rounded">download</span>Instalando... ${pct}%`;
                        if (!status.running) {
                            finished = true;
                            if (status.error) throw new Error(status.error);
                        }
                    } else {
                        finished = true;
                    }
                }

                await loadLauncherState();
                const installed = yelluInstances.find(item => item.version === version && item.name === name) || yelluInstances.find(item => item.version === version) || yelluInstances[0];
                if (installed) { selectedInstanceId = installed.id; saveSelectedInstance(); }

                closeInstanceModal();
                renderYelluInstances();
                updateYelluInstanceUI();

                const playStatus = document.getElementById('playStatus');
                if (playStatus) playStatus.textContent = `Versão ${version} instalada e pronta para jogar.`;
            }

        } catch (error) {
            console.error('Erro ao criar/instalar:', error);
            const playStatus = document.getElementById('playStatus');
            if (playStatus) playStatus.textContent = error.message || 'Erro ao criar/instalar instância.';
        } finally {
            createButton.disabled = false;
            createButton.innerHTML = '<span class="material-symbols-rounded">add</span>Criar instância';
        }

    }


    /* =====================================================
       RENDERIZAR INSTÂNCIAS
    ===================================================== */

    function renderYelluInstances() {

        const grid =
            document.querySelector(
                ".instances-grid"
            );


        if (!grid) {
            return;
        }


        const newCard =
            document.getElementById(
                "newInstanceCard"
            );


        grid
            .querySelectorAll(
                ".instance-card"
            )
            .forEach(card => {

                card.remove();

            });


        yelluInstances.forEach(
            instance => {

                const card =
                    createInstanceCard(
                        instance
                    );


                if (newCard) {

                    grid.insertBefore(
                        card,
                        newCard
                    );

                } else {

                    grid.appendChild(
                        card
                    );

                }

            }
        );


        setupInstanceCards();

        updateYelluInstanceUI();

    }


    /* =====================================================
       CRIAR CARD
    ===================================================== */

    function createInstanceCard(instance) {

        const card =
            document.createElement("div");


        card.className = "instance-card";
        card.dataset.instanceId = instance.id;


        if (
            instance.id ===
            selectedInstanceId
        ) {

            card.classList.add("selected");

        }


        let bannerClass = "";


        if (instance.version === "1.12.2") {
            bannerClass = "banner-purple";
        }

        else if (instance.version === "1.20.1") {
            bannerClass = "banner-blue";
        }

        else if (instance.version === "1.21.1") {
            bannerClass = "banner-green";
        }


        let shortVersion =
            instance.version;


        if (instance.version === "1.8.9") {
            shortVersion = "1.8";
        }

        else if (instance.version === "1.12.2") {
            shortVersion = "1.12";
        }

        else if (instance.version === "1.20.1") {
            shortVersion = "1.20";
        }

        else if (instance.version === "1.21.1") {
            shortVersion = "1.21";
        }


        const modsCount =
            Array.isArray(instance.mods)
                ? instance.mods.length
                : 0;


        card.innerHTML = `

            <div class="instance-banner ${bannerClass}">

                <div class="instance-version-icon">
                    ${escapeYelluHTML(shortVersion)}
                </div>

                <span class="instance-status">
                    Pronta
                </span>

            </div>


            <div class="instance-body">

                <div class="instance-title">

                    <div>

                        <h3>
                            ${escapeYelluHTML(instance.name)}
                        </h3>

                        <p>
                            Minecraft
                            ${escapeYelluHTML(instance.version)}
                        </p>

                    </div>


                    <button
                        class="more-button"
                        type="button"
                        aria-label="Mais opções"
                    >

                        <span class="material-symbols-rounded">
                            more_vert
                        </span>

                    </button>

                </div>


                <div class="instance-meta">

                    <span>

                        <span class="material-symbols-rounded">
                            memory
                        </span>

                        ${formatMemory(instance.memory)}

                    </span>


                    <span>

                        <span class="material-symbols-rounded">
                            extension
                        </span>

                        ${modsCount} mods

                    </span>

                </div>


                <button
                    class="instance-play"
                    data-version="${escapeYelluHTML(instance.version)}"
                    data-instance-id="${escapeYelluHTML(instance.id)}"
                    type="button"
                >

                    <span class="material-symbols-rounded">
                        play_arrow
                    </span>

                    Jogar

                </button>

            </div>

        `;


        /* =================================================
           JOGAR
        ================================================= */

        const playButton =
            card.querySelector(
                ".instance-play"
            );


        if (playButton) {

            playButton.addEventListener(
                "click",
                event => {

                    event.stopPropagation();


                    selectYelluInstance(
                        instance.id
                    );


                    openPage("play");

                }
            );

        }


        /* =================================================
           MAIS OPÇÕES
        ================================================= */

        const moreButton =
            card.querySelector(
                ".more-button"
            );


        if (moreButton) {

            moreButton.addEventListener(
                "click",
                event => {

                    event.stopPropagation();


                    alert(
                        `Instância: ${instance.name}\n` +
                        `Minecraft: ${instance.version}\n` +
                        `Loader: ${instance.loader}\n` +
                        `Memória: ${formatMemory(instance.memory)}`
                    );

                }
            );

        }


        return card;

    }


    /* =====================================================
       MEMÓRIA
    ===================================================== */

    function formatMemory(memory) {

        const value =
            Number(memory);


        if (
            !value ||
            value < 1024
        ) {

            return `${value || 0} MB`;

        }


        const gb =
            value / 1024;


        if (
            Number.isInteger(gb)
        ) {

            return `${gb} GB`;

        }


        return `${gb.toFixed(1)} GB`;

    }


    /* =====================================================
       ESCAPAR HTML
    ===================================================== */

    function escapeYelluHTML(text) {

        return String(text)
            .replace(/&/g, "&amp;")
            .replace(/</g, "&lt;")
            .replace(/>/g, "&gt;")
            .replace(/"/g, "&quot;")
            .replace(/'/g, "&#039;");

    }


    /* =====================================================
       BOTÃO NOVA INSTÂNCIA
    ===================================================== */

    function setupNewInstanceButton() {

        const button =
            document.getElementById(
                "newInstance"
            );


        const card =
            document.getElementById(
                "newInstanceCard"
            );


        if (button) {

            button.addEventListener(
                "click",
                event => {

                    event.preventDefault();

                    openInstanceModal();

                }
            );

        }


        if (card) {

            card.addEventListener(
                "click",
                event => {

                    event.preventDefault();

                    openInstanceModal();

                }
            );

        }

    }


    /* =====================================================
       INICIALIZAR
    ===================================================== */

    function setupPlayActions() {

        const playButton =
            document.getElementById(
                "playButton"
            );

        const changeInstanceButton =
            document.getElementById(
                "changeInstance"
            );

        const playStatus =
            document.getElementById(
                "playStatus"
            );


        if (playButton) {

            playButton.addEventListener(
                "click",
                async () => {

                    const selected =
                        getSelectedInstance();

                    if (!selected) {

                        if (playStatus) {
                            playStatus.textContent =
                                "Nenhuma versão instalada. Instale uma versão do Minecraft primeiro.";
                        }

                        return;
                    }

                    if (playStatus) {
                        playStatus.textContent =
                            `Iniciando ${selected.name}...`;
                    }

                    playButton.disabled = true;

                    try {
                        const result = await apiRequest("/api/launch", {
                            method: "POST",
                            headers: {
                                "Content-Type": "application/json"
                            },
                            body: JSON.stringify({
                                instanceId: selected.id
                            })
                        });

                        if (result && result.ok) {
                            if (playStatus) {
                                playStatus.textContent =
                                    `Minecraft ${selected.version} está iniciando.`;
                            }
                        } else {
                            if (playStatus) {
                                playStatus.textContent =
                                    result?.message || "Não foi possível iniciar o jogo.";
                            }
                        }

                    } catch (error) {
                        console.error("Falha ao lançar Minecraft:", error);

                        if (playStatus) {
                            playStatus.textContent =
                                yelluInstances.length === 0
                                    ? "Nenhuma versão instalada. Baixe uma versão do Minecraft antes de jogar."
                                    : "Backend offline. Inicie o servidor Python do launcher.";
                        }

                    } finally {
                        playButton.disabled = false;
                    }

                }
            );

        }


        if (changeInstanceButton) {

            changeInstanceButton.addEventListener(
                "click",
                () => {
                    openPage("instances");
                }
            );

        }

    }


    async function initializeYelluInstances() {

        console.log(
            "Inicializando instâncias..."
        );

        await loadLauncherState();
        await loadProfileFromBackend();

        // Fallback: se o backend não retornar instâncias, crie instâncias padrão locais
        if (!Array.isArray(yelluInstances) || yelluInstances.length === 0) {
            yelluInstances = [
                { id: 'yellu-1.8.9', name: 'Yellu 1.8.9', version: '1.8.9', loader: 'Vanilla', memory: 2048, mods: [] },
                { id: 'yellu-1.12.2', name: 'Yellu 1.12.2', version: '1.12.2', loader: 'Vanilla', memory: 2048, mods: [] },
                { id: 'yellu-1.20.1', name: 'Yellu 1.20.1', version: '1.20.1', loader: 'Vanilla', memory: 2048, mods: [] }
            ];
            saveYelluInstances();
        }

        if (!Array.isArray(yelluInstances)) {
            yelluInstances = [];
        }

        if (yelluInstances.length === 0) {
            selectedInstanceId = null;
        } else if (!selectedInstanceId || !yelluInstances.some(item => item.id === selectedInstanceId)) {
            selectedInstanceId = yelluInstances[0]?.id || null;
            saveSelectedInstance();
        }

        setupInstanceCards();
        setupNewInstanceButton();
        setupSkinControls();
        setupPlayActions();
        setupSettings();
        renderYelluInstances();
        updateYelluInstanceUI();

        const saveProfileButton = document.getElementById("saveProfile");
        if (saveProfileButton) {
            saveProfileButton.addEventListener("click", async () => {
                const usernameInput = document.getElementById("usernameInput");
                const uuidInput = document.getElementById("uuidInput");
                const profileStatus = document.getElementById("profileStatus");

                const profileData = readLocalProfile();
                profileData.profile = profileData.profile || {};
                profileData.profile.name = (usernameInput?.value || profileData.profile.name || "YelluPlayer").trim() || "YelluPlayer";
                profileData.profile.uuid = uuidInput?.value || profileData.profile.uuid || "00000000-0000-0000-0000-000000000000";

                try {
                    const response = await apiRequest("/api/profile", {
                        method: "POST",
                        headers: {
                            "Content-Type": "application/json"
                        },
                        body: JSON.stringify(profileData)
                    });

                    if (response && response.ok) {
                        hydrateProfileUI(response.profile || profileData);
                        if (profileStatus) {
                            profileStatus.textContent = "Perfil salvo com sucesso.";
                            profileStatus.style.color = "#62e29a";
                        }
                    } else {
                        localStorage.setItem("yellu-profile", JSON.stringify(profileData));
                        hydrateProfileUI(profileData);
                        if (profileStatus) {
                            profileStatus.textContent = "Perfil salvo localmente.";
                            profileStatus.style.color = "#f8d94a";
                        }
                    }
                } catch (error) {
                    localStorage.setItem("yellu-profile", JSON.stringify(profileData));
                    hydrateProfileUI(profileData);
                    if (profileStatus) {
                        profileStatus.textContent = "Backend offline. Perfil salvo localmente.";
                        profileStatus.style.color = "#f8d94a";
                    }
                }
            });
        }

        console.log(
            "Sistema de instâncias pronto!"
        );

    }


    // Settings: tabs and appearance
    function setupSettings() {
        // Tab switching
        document.querySelectorAll('.settings-tab').forEach(tab => {
            tab.addEventListener('click', () => {
                document.querySelectorAll('.settings-tab').forEach(t => t.classList.remove('active'));
                document.querySelectorAll('.settings-panel').forEach(p => p.classList.remove('active'));
                tab.classList.add('active');
                const panel = tab.dataset.settings;
                const el = document.querySelector(`.settings-panel[data-panel="${panel}"]`);
                if (el) el.classList.add('active');
            });
        });

        // Accent color
        const colorPicker = document.getElementById('accentColorPicker');
        const saved = localStorage.getItem('yellu-accent-color');
        if (saved && document.documentElement) {
            document.documentElement.style.setProperty('--accent-color', saved);
            if (colorPicker) colorPicker.value = saved;
        }

        if (colorPicker) {
            colorPicker.addEventListener('input', (e) => {
                const v = e.target.value;
                document.documentElement.style.setProperty('--accent-color', v);
                localStorage.setItem('yellu-accent-color', v);
            });
        }
    }

    initializeYelluInstances();

});