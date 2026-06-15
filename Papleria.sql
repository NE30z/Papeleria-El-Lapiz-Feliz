
DROP DATABASE IF EXISTS Papeleria;
CREATE DATABASE Papeleria CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE Papeleria;

-- TABLAS

CREATE TABLE categoria (
    id_categoria INT AUTO_INCREMENT PRIMARY KEY,
    nombre       VARCHAR(80)  NOT NULL UNIQUE,
    descripcion  VARCHAR(200),
    activo       TINYINT(1)   NOT NULL DEFAULT 1
);

CREATE TABLE unidad_medida (
    id_unidad   INT AUTO_INCREMENT PRIMARY KEY,
    nombre      VARCHAR(40) NOT NULL UNIQUE,
    abreviatura VARCHAR(10) NOT NULL
);

CREATE TABLE proveedor (
    id_proveedor INT AUTO_INCREMENT PRIMARY KEY,
    nombre       VARCHAR(120) NOT NULL,
    contacto     VARCHAR(100),
    telefono     VARCHAR(20),
    email        VARCHAR(120),
    dias_credito INT         NOT NULL DEFAULT 0,
    activo       TINYINT(1)  NOT NULL DEFAULT 1
);

CREATE TABLE producto (
    id_producto   INT AUTO_INCREMENT PRIMARY KEY,
    codigo        VARCHAR(30)   NOT NULL UNIQUE,
    nombre        VARCHAR(120)  NOT NULL,
    descripcion   VARCHAR(200),
    precio_compra DECIMAL(10,2) NOT NULL DEFAULT 0,
    precio_venta  DECIMAL(10,2) NOT NULL DEFAULT 0,
    stock_actual  DECIMAL(10,2) NOT NULL DEFAULT 0,
    stock_minimo  DECIMAL(10,2) NOT NULL DEFAULT 5,
    id_categoria  INT           NOT NULL,
    id_unidad     INT           NOT NULL DEFAULT 1,
    id_proveedor  INT           NOT NULL,
    activo        TINYINT(1)    NOT NULL DEFAULT 1,
    fecha_alta    DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_categoria) REFERENCES categoria(id_categoria),
    FOREIGN KEY (id_unidad)    REFERENCES unidad_medida(id_unidad),
    FOREIGN KEY (id_proveedor) REFERENCES proveedor(id_proveedor)
);

CREATE TABLE compania_telefonica (
    id_compania  INT AUTO_INCREMENT PRIMARY KEY,
    nombre       VARCHAR(60)  NOT NULL UNIQUE,
    comision_pct DECIMAL(5,2) NOT NULL DEFAULT 3.00,
    activa       TINYINT(1)   NOT NULL DEFAULT 1
);

CREATE TABLE recarga_monto (
    id_monto    INT AUTO_INCREMENT PRIMARY KEY,
    id_compania INT          NOT NULL,
    monto       DECIMAL(8,2) NOT NULL,
    activo      TINYINT(1)   NOT NULL DEFAULT 1,
    FOREIGN KEY (id_compania) REFERENCES compania_telefonica(id_compania)
);

CREATE TABLE cliente (
    id_cliente INT AUTO_INCREMENT PRIMARY KEY,
    nombre     VARCHAR(80) NOT NULL,
    apellidos  VARCHAR(80),
    telefono   VARCHAR(20),
    email      VARCHAR(120),
    tipo       ENUM('publico_general','estudiante','mayorista','escuela') NOT NULL DEFAULT 'publico_general',
    activo     TINYINT(1)  NOT NULL DEFAULT 1,
    fecha_alta DATETIME    NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE empleado (
    id_empleado   INT AUTO_INCREMENT PRIMARY KEY,
    nombre        VARCHAR(80)  NOT NULL,
    apellidos     VARCHAR(80)  NOT NULL,
    puesto        ENUM('Dueño','Encargado','Cajero','Ayudante') NOT NULL,
    telefono      VARCHAR(20),
    usuario       VARCHAR(60)  NOT NULL UNIQUE,
    contrasena    VARCHAR(255) NOT NULL,
    activo        TINYINT(1)   NOT NULL DEFAULT 1,
    fecha_ingreso DATE,
    fecha_baja    DATE,
    fecha_alta    DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE servicio (
    id_servicio INT AUTO_INCREMENT PRIMARY KEY,
    nombre      VARCHAR(80)  NOT NULL UNIQUE,
    descripcion VARCHAR(200),
    precio      DECIMAL(8,2) NOT NULL CHECK (precio >= 0),
    unidad      VARCHAR(30)  NOT NULL DEFAULT 'por hoja',
    activo      TINYINT(1)   NOT NULL DEFAULT 1
);

CREATE TABLE venta (
    id_venta     INT AUTO_INCREMENT PRIMARY KEY,
    folio        VARCHAR(20)   NOT NULL UNIQUE,
    id_cliente   INT,
    id_empleado  INT           NOT NULL,
    fecha_venta  DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    subtotal     DECIMAL(12,2) NOT NULL DEFAULT 0,
    descuento    DECIMAL(12,2) NOT NULL DEFAULT 0,
    total        DECIMAL(12,2) NOT NULL DEFAULT 0,
    metodo_pago  ENUM('efectivo','tarjeta','transferencia') NOT NULL DEFAULT 'efectivo',
    monto_pagado DECIMAL(12,2) NOT NULL DEFAULT 0,
    cambio       DECIMAL(12,2) NOT NULL DEFAULT 0,
    estado       ENUM('pagada','cancelada','devuelta') NOT NULL DEFAULT 'pagada',
    notas        VARCHAR(200),
    FOREIGN KEY (id_cliente)  REFERENCES cliente(id_cliente),
    FOREIGN KEY (id_empleado) REFERENCES empleado(id_empleado)
);

CREATE TABLE detalle_venta (
    id_detalle      INT AUTO_INCREMENT PRIMARY KEY,
    id_venta        INT           NOT NULL,
    id_producto     INT           NOT NULL,
    cantidad        DECIMAL(10,2) NOT NULL,
    precio_unitario DECIMAL(10,2) NOT NULL,
    subtotal        DECIMAL(12,2) NOT NULL,
    FOREIGN KEY (id_venta)    REFERENCES venta(id_venta),
    FOREIGN KEY (id_producto) REFERENCES producto(id_producto)
);

CREATE TABLE recarga (
    id_recarga  INT AUTO_INCREMENT PRIMARY KEY,
    folio       VARCHAR(20)  NOT NULL UNIQUE,
    id_compania INT          NOT NULL,
    id_empleado INT          NOT NULL,
    id_cliente  INT,
    numero_tel  VARCHAR(15)  NOT NULL,
    monto       DECIMAL(8,2) NOT NULL,
    comision    DECIMAL(8,2) NOT NULL DEFAULT 0,
    fecha       DATETIME     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    estado      ENUM('exitosa','fallida','cancelada') NOT NULL DEFAULT 'exitosa',
    FOREIGN KEY (id_compania) REFERENCES compania_telefonica(id_compania),
    FOREIGN KEY (id_empleado) REFERENCES empleado(id_empleado),
    FOREIGN KEY (id_cliente)  REFERENCES cliente(id_cliente)
);

CREATE TABLE servicio_prestado (
    id_servicio_p INT AUTO_INCREMENT PRIMARY KEY,
    folio         VARCHAR(20)   NOT NULL UNIQUE,
    id_servicio   INT           NOT NULL,
    id_empleado   INT           NOT NULL,
    id_cliente    INT,
    cantidad      DECIMAL(10,2) NOT NULL DEFAULT 1,
    precio_unit   DECIMAL(8,2)  NOT NULL,
    total         DECIMAL(12,2) NOT NULL,
    descripcion   VARCHAR(200),
    fecha         DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    estado        ENUM('pagado','cancelado') NOT NULL DEFAULT 'pagado',
    FOREIGN KEY (id_servicio)  REFERENCES servicio(id_servicio),
    FOREIGN KEY (id_empleado)  REFERENCES empleado(id_empleado),
    FOREIGN KEY (id_cliente)   REFERENCES cliente(id_cliente)
);

CREATE TABLE orden_compra (
    id_orden     INT AUTO_INCREMENT PRIMARY KEY,
    folio        VARCHAR(20)   NOT NULL UNIQUE,
    id_proveedor INT           NOT NULL,
    id_empleado  INT           NOT NULL,
    fecha_orden  DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    fecha_llegada DATE,
    total        DECIMAL(12,2) NOT NULL DEFAULT 0,
    estado       ENUM('pendiente','recibida','cancelada') NOT NULL DEFAULT 'pendiente',
    notas        VARCHAR(200),
    FOREIGN KEY (id_proveedor) REFERENCES proveedor(id_proveedor),
    FOREIGN KEY (id_empleado)  REFERENCES empleado(id_empleado)
);

CREATE TABLE detalle_orden_compra (
    id_detalle        INT AUTO_INCREMENT PRIMARY KEY,
    id_orden          INT           NOT NULL,
    id_producto       INT           NOT NULL,
    cantidad_pedida   DECIMAL(10,2) NOT NULL,
    cantidad_recibida DECIMAL(10,2) NOT NULL DEFAULT 0,
    costo_unitario    DECIMAL(10,2) NOT NULL,
    subtotal          DECIMAL(12,2) NOT NULL,
    FOREIGN KEY (id_orden)    REFERENCES orden_compra(id_orden),
    FOREIGN KEY (id_producto) REFERENCES producto(id_producto)
);

CREATE TABLE gasto (
    id_gasto    INT AUTO_INCREMENT PRIMARY KEY,
    concepto    VARCHAR(150) NOT NULL,
    categoria   ENUM('renta','luz','agua','telefono','internet','surtido','nomina','limpieza','publicidad','otros') NOT NULL,
    monto       DECIMAL(12,2) NOT NULL,
    id_empleado INT           NOT NULL,
    fecha       DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    notas       VARCHAR(200),
    FOREIGN KEY (id_empleado) REFERENCES empleado(id_empleado)
);

CREATE TABLE ajuste_inventario (
    id_ajuste      INT AUTO_INCREMENT PRIMARY KEY,
    id_producto    INT           NOT NULL,
    id_empleado    INT           NOT NULL,
    tipo           ENUM('entrada','salida','merma','robo','correccion') NOT NULL,
    cantidad       DECIMAL(10,2) NOT NULL,
    stock_anterior DECIMAL(10,2) NOT NULL,
    stock_nuevo    DECIMAL(10,2) NOT NULL,
    motivo         VARCHAR(200)  NOT NULL,
    fecha          DATETIME      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (id_producto) REFERENCES producto(id_producto),
    FOREIGN KEY (id_empleado) REFERENCES empleado(id_empleado)
);

CREATE TABLE auditoria (
    id_auditoria INT AUTO_INCREMENT PRIMARY KEY,
    tabla        VARCHAR(60)  NOT NULL,
    operacion    ENUM('INSERT','UPDATE','DELETE') NOT NULL,
    id_registro  INT,
    descripcion  TEXT,
    fecha        DATETIME NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- TRIGGERS

-- T1: Cantidad en detalle_venta mayor a 0
DELIMITER //
CREATE TRIGGER ValidarCantidadVenta
BEFORE INSERT ON detalle_venta
FOR EACH ROW
BEGIN
    IF NEW.cantidad <= 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Error: La cantidad debe ser mayor que 0';
    END IF;
END //
DELIMITER ;

-- T2: Verificar stock antes de vender
DELIMITER //
CREATE TRIGGER CheckStockAntesDeVenta
BEFORE INSERT ON detalle_venta
FOR EACH ROW
BEGIN
    DECLARE stock_disponible DECIMAL(10,2);
    SELECT stock_actual INTO stock_disponible FROM producto WHERE id_producto = NEW.id_producto;
    IF NEW.cantidad > stock_disponible THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Error: Stock insuficiente para el producto';
    END IF;
END //
DELIMITER ;

-- T3: Descontar stock al vender
DELIMITER //
CREATE TRIGGER DescontarStockAlVender
AFTER INSERT ON detalle_venta
FOR EACH ROW
BEGIN
    UPDATE producto SET stock_actual = stock_actual - NEW.cantidad WHERE id_producto = NEW.id_producto;
END //
DELIMITER ;

-- T4: Auditoría al registrar una venta
DELIMITER //
CREATE TRIGGER AuditoriaInsertVenta
AFTER INSERT ON venta
FOR EACH ROW
BEGIN
    INSERT INTO auditoria (tabla, operacion, id_registro, descripcion)
    VALUES ('venta', 'INSERT', NEW.id_venta,
            CONCAT('Venta registrada. Folio: ', NEW.folio, ' | Total: $', NEW.total, ' | Pago: ', NEW.metodo_pago));
END //
DELIMITER ;

-- T5: Precio de venta no puede ser menor al de compra (INSERT)
DELIMITER //
CREATE TRIGGER ValidarPrecioProducto
BEFORE INSERT ON producto
FOR EACH ROW
BEGIN
    IF NEW.precio_venta < NEW.precio_compra THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Error: El precio de venta no puede ser menor al precio de compra';
    END IF;
END //
DELIMITER ;

-- T6: Precio de venta no puede ser menor al de compra (UPDATE)
DELIMITER //
CREATE TRIGGER ValidarPrecioProductoUpdate
BEFORE UPDATE ON producto
FOR EACH ROW
BEGIN
    IF NEW.precio_venta < NEW.precio_compra THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Error: El precio de venta no puede ser menor al precio de compra';
    END IF;
END //
DELIMITER ;

-- T7: Restaurar stock si se cancela una venta
DELIMITER //
CREATE TRIGGER RestaurarStockAlCancelar
BEFORE UPDATE ON venta
FOR EACH ROW
BEGIN
    IF NEW.estado = 'cancelada' AND OLD.estado = 'pagada' THEN
        UPDATE producto p
        JOIN detalle_venta dv ON dv.id_producto = p.id_producto
        SET p.stock_actual = p.stock_actual + dv.cantidad
        WHERE dv.id_venta = OLD.id_venta;

        INSERT INTO auditoria (tabla, operacion, id_registro, descripcion)
        VALUES ('venta', 'UPDATE', OLD.id_venta,
                CONCAT('Venta cancelada. Folio: ', OLD.folio, ' | Stock restaurado'));
    END IF;
END //
DELIMITER ;

-- T8: Calcular comisión de recarga automáticamente
DELIMITER //
CREATE TRIGGER CalcularComisionRecarga
BEFORE INSERT ON recarga
FOR EACH ROW
BEGIN
    DECLARE pct DECIMAL(5,2);
    SELECT comision_pct INTO pct FROM compania_telefonica WHERE id_compania = NEW.id_compania;
    SET NEW.comision = ROUND(NEW.monto * pct / 100, 2);
END //
DELIMITER ;

-- T9: Validar que el número de teléfono tenga 10 dígitos
DELIMITER //
CREATE TRIGGER ValidarNumeroTelefono
BEFORE INSERT ON recarga
FOR EACH ROW
BEGIN
    IF NEW.numero_tel NOT REGEXP '^[0-9]{10}$' THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Error: El número de teléfono debe tener exactamente 10 dígitos';
    END IF;
END //
DELIMITER ;

-- T10: Cantidad de servicio prestado mayor a 0
DELIMITER //
CREATE TRIGGER ValidarCantidadServicio
BEFORE INSERT ON servicio_prestado
FOR EACH ROW
BEGIN
    IF NEW.cantidad <= 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Error: La cantidad del servicio debe ser mayor que 0';
    END IF;
END //
DELIMITER ;

-- T11: Validar fecha de baja del empleado
DELIMITER //
CREATE TRIGGER ValidarFechaBajaEmpleado
BEFORE UPDATE ON empleado
FOR EACH ROW
BEGIN
    IF NEW.fecha_baja IS NOT NULL THEN
        IF NEW.fecha_baja > CURDATE() THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Error: La fecha de baja no puede ser mayor a la fecha actual';
        ELSEIF NEW.fecha_baja < NEW.fecha_ingreso THEN
            SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Error: La fecha de baja no puede ser menor a la fecha de ingreso';
        END IF;
    END IF;
END //
DELIMITER ;

-- T12: Reponer stock al recibir orden de compra
DELIMITER //
CREATE TRIGGER ReponerStockOrdenCompra
AFTER UPDATE ON detalle_orden_compra
FOR EACH ROW
BEGIN
    DECLARE cantidad_nueva DECIMAL(10,2);
    SET cantidad_nueva = NEW.cantidad_recibida - OLD.cantidad_recibida;
    IF cantidad_nueva > 0 THEN
        UPDATE producto
        SET stock_actual = stock_actual + cantidad_nueva, precio_compra = NEW.costo_unitario
        WHERE id_producto = NEW.id_producto;

        INSERT INTO auditoria (tabla, operacion, id_registro, descripcion)
        VALUES ('detalle_orden_compra', 'UPDATE', NEW.id_detalle,
                CONCAT('Stock repuesto. Producto id:', NEW.id_producto, ' | Cantidad: +', cantidad_nueva));
    END IF;
END //
DELIMITER ;

-- T13: Monto de recarga mayor a 0
DELIMITER //
CREATE TRIGGER ValidarMontoRecarga
BEFORE INSERT ON recarga
FOR EACH ROW
BEGIN
    IF NEW.monto <= 0 THEN
        SIGNAL SQLSTATE '45000' SET MESSAGE_TEXT = 'Error: El monto de la recarga debe ser mayor que 0';
    END IF;
END //
DELIMITER ;

-- T14: Auditoría al desactivar un producto
DELIMITER //
CREATE TRIGGER AuditoriaDesactivarProducto
BEFORE UPDATE ON producto
FOR EACH ROW
BEGIN
    IF OLD.activo = 1 AND NEW.activo = 0 THEN
        INSERT INTO auditoria (tabla, operacion, id_registro, descripcion)
        VALUES ('producto', 'UPDATE', OLD.id_producto,
                CONCAT('Producto desactivado. Código: ', OLD.codigo, ' | Nombre: ', OLD.nombre, ' | Stock: ', OLD.stock_actual));
    END IF;
END //
DELIMITER ;


-- DATOS aqui hice la entrevista


INSERT INTO unidad_medida (nombre, abreviatura) VALUES
('Pieza','pza'),('Caja','cja'),('Paquete','paq'),
('Hoja','hja'),('Rollo','rll'),('Juego','jgo'),('Litro','ltr');

INSERT INTO categoria (nombre, descripcion) VALUES
('Escritura',       'Lápices, plumas, plumones, marcadores'),
('Cuadernos',       'Cuadernos, libretas, blocks, hojas'),
('Arte y Dibujo',   'Pinturas, pinceles, colores, acuarelas'),
('Oficina',         'Engrapadoras, perforadoras, clips, tijeras'),
('Tecnología',      'USB, calculadoras, pilas, cables'),
('Papel',           'Resmas, cartulinas, papel de colores'),
('Didáctico',       'Material escolar, compases, reglas, protractores'),
('Embalaje',        'Cintas, bolsas, papel para envolver'),
('Snacks y Dulces', 'Dulces, gomitas, frituras para revender'),
('Higiene',         'Gel antibacterial, cubrebocas, pañuelos');

INSERT INTO proveedor (nombre, contacto, telefono, dias_credito) VALUES
('Norma Distribuciones', 'Juan Pérez',   '5551234567', 30),
('Papelera del Centro',  'María García', '5559876543', 15),
('Bic México',           'Ana Ruiz',     '5554321098', 30),
('Faber-Castell México', 'Carlos López', '5558765432', 45),
('Dulcería El Mayoreo',  'Rosa Medina',  '5553219876',  0);

INSERT INTO empleado (nombre, apellidos, puesto, telefono, usuario, contrasena, fecha_ingreso) VALUES
('Rosa',    'Martínez Sanchez', 'Dueño',     '5551001001', 'Dueño',  SHA2('Dueno2024', 256), '2018-03-01'),
('Ricardo',  'Trejo Sanchez',   'Encargado', '5551002002', 'Ricardo', SHA2('Carmen123', 256), '2020-06-15'),
('Luis',    'Hernández Cruz', 'Cajero',    '5551003003', 'Luis_c', SHA2('Luis456',   256), '2022-01-10'),
('Valeria', 'Torres Mendoza', 'Ayudante',  '5551004004', 'Vale',   SHA2('Vale789',   256), '2023-08-20');




INSERT INTO compania_telefonica (nombre, comision_pct) VALUES
('Telcel',3.50),('AT&T',3.00),('Movistar',3.00),
('Unefon',4.00),('Virgin',4.00),('Bait',2.50);

INSERT INTO recarga_monto (id_compania, monto) VALUES
(1,10),(1,20),(1,30),(1,50),(1,100),(1,200),
(2,10),(2,20),(2,30),(2,50),(2,100),
(3,10),(3,20),(3,50),(3,100),
(4,20),(4,50),(4,100),
(5,20),(5,50),(5,100),
(6,10),(6,20),(6,30),(6,50),(6,100);

INSERT INTO servicio (nombre, descripcion, precio, unidad) VALUES
('Copia B/N',           'Fotocopia en blanco y negro',         1.00, 'por hoja'),
('Copia Color',         'Fotocopia a color',                    3.50, 'por hoja'),
('Impresión B/N',       'Impresión en blanco y negro',          2.00, 'por hoja'),
('Impresión Color',     'Impresión a color',                    5.00, 'por hoja'),
('Plastificado Carta',  'Plastificado tamaño carta',           15.00, 'por hoja'),
('Plastificado Oficio', 'Plastificado tamaño oficio',          18.00, 'por hoja'),
('Engargolado',         'Engargolado con argolla y portada',   25.00, 'por pieza'),
('Escaneo',             'Escaneo y envío por WhatsApp/email',   5.00, 'por hoja'),
('Anillado',            'Anillado con pasta transparente',     30.00, 'por pieza'),
('Impresión foto 10x15','Fotografía 10x15 cm en papel foto',  12.00, 'por pieza');

INSERT INTO cliente (nombre, apellidos, telefono, tipo) VALUES
('Público',      'General',       '',           'publico_general'),
('Escuela Prim.','Benito Juárez', '5552223344', 'escuela'),
('Ana',          'García López',  '5551234500', 'estudiante'),
('Librería',     'El Saber',      '5559988776', 'mayorista'),
('Pedro',        'Ruiz',          '5554445566', 'estudiante');

INSERT INTO producto (codigo,nombre,descripcion,precio_compra,precio_venta,stock_actual,stock_minimo,id_categoria,id_unidad,id_proveedor) VALUES
('ESC-001','Lápiz #2 Staedtler','Caja 12 pzas HB',        14.00, 30.00,  80, 20, 1,2,1),
('ESC-002','Pluma BIC Azul',    'Caja 12 pzas',           16.00, 35.00, 100, 25, 1,2,3),
('ESC-003','Pluma BIC Roja',    'Caja 12 pzas',           16.00, 35.00,  60, 20, 1,2,3),
('ESC-004','Marcador Permanent','Punta gruesa negro',       6.00, 14.00, 200, 40, 1,1,1),
('ESC-005','Plumón escolar 12c','Set lavable colores',     20.00, 45.00,  50, 15, 1,2,1),
('CUA-001','Cuaderno 100 hojas','Scribe cuadriculado',     20.00, 45.00,  90, 20, 2,1,1),
('CUA-002','Cuaderno 200 hojas','Scribe doble raya',       32.00, 70.00,  60, 15, 2,1,1),
('CUA-003','Libreta argollada', 'A4 200 hojas',            28.00, 60.00,  40, 10, 2,1,1),
('CUA-004','Block de notas',    '100 hojas amarillo',       8.00, 18.00,  55, 15, 2,1,1),
('ART-001','Colores 24 pzas',   'Faber-Castell largos',   50.00,110.00,  30,  8, 3,2,4),
('ART-002','Acuarelas 12 col',  'Pelikan con pincel',     35.00, 80.00,  25,  8, 3,2,4),
('ART-003','Set pinceles x6',   'Para acuarela',          22.00, 50.00,  20,  5, 3,2,4),
('OFI-001','Tijeras Faber',     'Punta redonda 17cm',     10.00, 24.00,  45, 12, 4,1,4),
('OFI-002','Engrapadora',       'Metálica 25 hojas',      48.00,105.00,  15,  4, 4,1,2),
('OFI-003','Cinta adhesiva',    'Transparente 18mm',       3.50,  9.00, 180, 50, 4,1,2),
('OFI-004','Pegamento barra',   'Pritt 40g',               7.00, 16.00,  90, 25, 4,1,1),
('OFI-005','Clips caja 100',    'Metálicos 33mm',          6.00, 14.00,  80, 20, 4,2,2),
('OFI-006','Grapas caja 5000',  'Estándar 26/6',           7.00, 16.00,  60, 15, 4,2,2),
('DID-001','Regla 30cm',        'Plástica transparente',   3.00,  8.00, 100, 25, 7,1,1),
('DID-002','Compás metálico',   'Con lápiz incluido',     15.00, 38.00,  22,  6, 7,1,4),
('DID-003','Transportador',     '180° plástico',           2.50,  7.00,  80, 20, 7,1,1),
('DID-004','Escuadra 45°',      'Plástica 30cm',           4.00, 10.00,  70, 20, 7,1,1),
('TEC-001','Calculadora cient.','Casio FX-991',           155.00,300.00, 12,  3, 5,1,2),
('TEC-002','Calculadora básica','Casio HS-8VA',            35.00, 75.00, 20,  5, 5,1,2),
('TEC-003','USB 32GB',          'Kingston DataTraveler',   70.00,145.00, 18,  4, 5,1,2),
('TEC-004','Pilas AA x4',       'Duracell alcalinas',      16.00, 35.00, 50, 15, 5,2,2),
('PAP-001','Resma papel carta', '500 hojas 75g bond',      50.00,105.00, 40, 10, 6,2,2),
('PAP-002','Cartulina blanca',  '61x91cm bristol',          3.00,  7.00,300, 60, 6,1,2),
('PAP-003','Papel china colores','Para manualidades',       1.00,  3.00,500,100, 6,1,2),
('EMB-001','Cinta canela 48mm', 'Rollo 50m empaque',        7.00, 17.00,100, 25, 8,1,2),
('DUL-001','Gomitas bolsa',     'Surtidas 100g',            5.00, 12.00,150, 30, 9,1,5),
('DUL-002','Paletas Tutsi',     'Bolsa 24 piezas',         18.00, 40.00, 80, 20, 9,2,5),
('HIG-001','Gel antibacterial', '500ml con bomba',         25.00, 55.00, 30,  8,10,1,2);

-- Venta de prueba
INSERT INTO venta (folio, id_cliente, id_empleado, subtotal, total, metodo_pago, monto_pagado, cambio)
VALUES ('VTA-000001', 1, 3, 53.00, 53.00, 'efectivo', 60.00, 7.00);

INSERT INTO detalle_venta (id_venta, id_producto, cantidad, precio_unitario, subtotal)
VALUES (1, 1, 1, 30.00, 30.00), (1, 6, 1, 45.00, 45.00);

-- Recarga de prueba
INSERT INTO recarga (folio, id_compania, id_empleado, numero_tel, monto)
VALUES ('REC-000001', 1, 3, '5551234567', 50.00);

-- Servicio de prueba
INSERT INTO servicio_prestado (folio, id_servicio, id_empleado, cantidad, precio_unit, total, descripcion)
VALUES ('SRV-000001', 1, 3, 5, 1.00, 5.00, 'Copias B/N de tarea');

-- Gastos de prueba
INSERT INTO gasto (concepto, categoria, monto, id_empleado) VALUES
('Renta del local mes actual', 'renta',   3500.00, 1),
('Luz bimestral CFE',          'luz',      800.00, 1),
('Surtido papelería',          'surtido', 2500.00, 1),
('Internet mensual',           'internet', 350.00, 1);

-- Orden de compra de prueba
INSERT INTO orden_compra (folio, id_proveedor, id_empleado, fecha_llegada, total, estado)
VALUES ('OC-000001', 1, 1, DATE_ADD(CURDATE(), INTERVAL 5 DAY), 1400.00, 'pendiente');

INSERT INTO detalle_orden_compra (id_orden, id_producto, cantidad_pedida, costo_unitario, subtotal)
VALUES (1,1,50,14.00,700.00),(1,6,30,20.00,600.00),(1,15,10,3.50,35.00);

-- ================================================
-- VISTAS
-- ================================================

-- ¿Cuánto queda de cada producto?
CREATE VIEW v_stock_actual AS
SELECT p.codigo, p.nombre, c.nombre AS categoria,
       p.stock_actual AS cantidad_disponible,
       p.stock_minimo AS minimo_requerido,
       um.abreviatura AS unidad,
       CASE
           WHEN p.stock_actual = 0               THEN 'SIN STOCK'
           WHEN p.stock_actual <= p.stock_minimo THEN 'STOCK BAJO'
           ELSE 'DISPONIBLE'
       END AS estado
FROM producto p
JOIN categoria     c  ON c.id_categoria = p.id_categoria
JOIN unidad_medida um ON um.id_unidad   = p.id_unidad
WHERE p.activo = 1
ORDER BY estado, p.nombre;

-- ¿Qué productos necesito pedir?
CREATE VIEW v_productos_pedir AS
SELECT p.codigo, p.nombre, c.nombre AS categoria,
       p.stock_actual, p.stock_minimo,
       (p.stock_minimo - p.stock_actual) AS faltante,
       pr.nombre AS proveedor, pr.telefono
FROM producto p
JOIN categoria c  ON c.id_categoria  = p.id_categoria
JOIN proveedor pr ON pr.id_proveedor = p.id_proveedor
WHERE p.activo = 1 AND p.stock_actual <= p.stock_minimo
ORDER BY faltante DESC;

-- Ventas del día
CREATE VIEW v_ventas_hoy AS
SELECT v.folio, TIME_FORMAT(v.fecha_venta,'%H:%i') AS hora,
       CONCAT(IFNULL(c.nombre,''),' ',IFNULL(c.apellidos,'')) AS cliente,
       CONCAT(e.nombre,' ',e.apellidos) AS cajero,
       v.subtotal, v.descuento, v.total, v.metodo_pago, v.estado
FROM venta v
LEFT JOIN cliente  c ON c.id_cliente  = v.id_cliente
JOIN      empleado e ON e.id_empleado = v.id_empleado
WHERE DATE(v.fecha_venta) = CURDATE()
ORDER BY v.fecha_venta DESC;

-- Resumen de ventas por día
CREATE VIEW v_resumen_diario AS
SELECT DATE(fecha_venta) AS fecha,
       COUNT(*)          AS num_ventas,
       SUM(total)        AS total_vendido,
       AVG(total)        AS ticket_promedio,
       SUM(CASE WHEN metodo_pago='efectivo'      THEN total ELSE 0 END) AS efectivo,
       SUM(CASE WHEN metodo_pago='tarjeta'       THEN total ELSE 0 END) AS tarjeta,
       SUM(CASE WHEN metodo_pago='transferencia' THEN total ELSE 0 END) AS transferencia
FROM venta WHERE estado='pagada'
GROUP BY DATE(fecha_venta)
ORDER BY fecha DESC;

-- Comisiones de recargas del mes
CREATE VIEW v_recargas_resumen AS
SELECT comp.nombre AS compania,
       COUNT(r.id_recarga) AS num_recargas,
       SUM(r.monto)        AS monto_total,
       SUM(r.comision)     AS comision_total
FROM recarga r
JOIN compania_telefonica comp ON comp.id_compania = r.id_compania
WHERE r.estado = 'exitosa'
  AND MONTH(r.fecha) = MONTH(CURDATE())
  AND YEAR(r.fecha)  = YEAR(CURDATE())
GROUP BY comp.id_compania, comp.nombre
ORDER BY comision_total DESC;

-- Servicios prestados del mes
CREATE VIEW v_servicios_resumen AS
SELECT s.nombre AS servicio,
       COUNT(sp.id_servicio_p) AS veces_prestado,
       SUM(sp.cantidad)        AS total_unidades,
       SUM(sp.total)           AS ingresos
FROM servicio_prestado sp
JOIN servicio s ON s.id_servicio = sp.id_servicio
WHERE sp.estado = 'pagado'
  AND MONTH(sp.fecha) = MONTH(CURDATE())
  AND YEAR(sp.fecha)  = YEAR(CURDATE())
GROUP BY s.id_servicio, s.nombre
ORDER BY ingresos DESC;

-- Productos más vendidos
CREATE VIEW v_top_ventas AS
SELECT p.codigo, p.nombre, c.nombre AS categoria,
       SUM(dv.cantidad)                              AS unidades_vendidas,
       SUM(dv.subtotal)                              AS ingresos_totales,
       SUM(dv.cantidad * p.precio_compra)            AS costo_total,
       SUM(dv.subtotal) - SUM(dv.cantidad * p.precio_compra) AS ganancia
FROM detalle_venta dv
JOIN venta     v ON v.id_venta    = dv.id_venta AND v.estado = 'pagada'
JOIN producto  p ON p.id_producto = dv.id_producto
JOIN categoria c ON c.id_categoria = p.id_categoria
GROUP BY p.id_producto, p.codigo, p.nombre, c.nombre
ORDER BY unidades_vendidas DESC;

-- Valor del inventario por categoría
CREATE VIEW v_valor_inventario AS
SELECT c.nombre AS categoria,
       COUNT(p.id_producto)                            AS num_productos,
       ROUND(SUM(p.stock_actual * p.precio_compra),2) AS valor_costo,
       ROUND(SUM(p.stock_actual * p.precio_venta),2)  AS valor_venta,
       ROUND(SUM(p.stock_actual*(p.precio_venta - p.precio_compra)),2) AS ganancia_potencial
FROM producto p
JOIN categoria c ON c.id_categoria = p.id_categoria
WHERE p.activo = 1
GROUP BY c.id_categoria, c.nombre
ORDER BY valor_costo DESC;

-- Gastos del mes
CREATE VIEW v_gastos_mes AS
SELECT categoria,
       COUNT(*)   AS num_gastos,
       SUM(monto) AS total
FROM gasto
WHERE MONTH(fecha) = MONTH(CURDATE())
  AND YEAR(fecha)  = YEAR(CURDATE())
GROUP BY categoria
ORDER BY total DESC;

-- Rentabilidad por producto
CREATE VIEW v_rentabilidad AS
SELECT p.codigo, p.nombre, c.nombre AS categoria,
       p.precio_compra, p.precio_venta,
       ROUND(p.precio_venta - p.precio_compra, 2) AS ganancia_unitaria,
       ROUND((p.precio_venta - p.precio_compra) / p.precio_compra * 100, 1) AS margen_pct
FROM producto p
JOIN categoria c ON c.id_categoria = p.id_categoria
WHERE p.activo = 1
ORDER BY margen_pct DESC;

-- Log de auditoría
CREATE VIEW v_auditoria AS
SELECT id_auditoria, tabla, operacion, id_registro, descripcion,
       DATE_FORMAT(fecha,'%d/%m/%Y %H:%i:%s') AS fecha_hora
FROM auditoria
ORDER BY fecha DESC;


-- VERIFICACIÓN
SELECT 'Base de datos Papeleria creada exitosamente' AS resultado;

SELECT trigger_name       AS Trigger_Nombre,
       event_object_table AS Tabla,
       event_manipulation AS Evento,
       action_timing      AS Momento
FROM information_schema.triggers
WHERE trigger_schema = 'Papeleria'
ORDER BY event_object_table, action_timing;